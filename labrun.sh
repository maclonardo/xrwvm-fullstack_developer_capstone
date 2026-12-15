#!/usr/bin/env bash
# Capstone deployment helper for the IBM Skills Network "Containerize" lab.
# Usage (one stage at a time, from /home/project):   bash labrun.sh 1   (then 2, 3, 4)
#   1  clone the public repo, start Express+Mongo (:3030) and the sentiment analyzer (:5050)
#   2  point Django at those services and build the React front end
#   3  build and push the image, deploy to Kubernetes, expose on :8000
#   4  verify, write the deploymentURL file, and serve answers/ read-only on :9000
# Every stage logs to answers/stageN.log.
set -u
LABUSER="haziqabdrash"
LABHOST="theiadockernext-0-labs-prod-theiak8s-4-tor01.proxy.cognitiveclass.ai"
REPO="https://github.com/maclonardo/xrwvm-fullstack_developer_capstone.git"
ROOT=/home/project
APP="$ROOT/xrwvm-fullstack_developer_capstone"
ANS="$ROOT/answers"
url() { echo "https://${LABUSER}-$1.${LABHOST}"; }
BACKEND="$(url 3030)"
SENTI="$(url 5050)/"
FRONT="$(url 8000)/"
mkdir -p "$ANS"
STAGE="${1:-}"
exec > >(tee -a "$ANS/stage${STAGE}.log") 2>&1
echo "=== stage ${STAGE} $(date -u +%FT%TZ)"

wait_http() {  # wait_http <url> <seconds>
  for _ in $(seq 1 "$2"); do
    curl -s -m 5 -o /dev/null "$1" && return 0
    sleep 2
  done
  return 1
}

stage1() {
  cd "$ROOT" || exit 1
  [ -d "$APP" ] || git clone "$REPO"
  cd "$APP" && { git pull -q || true; }
  echo "--- Express + Mongo"
  cd "$APP/server/database" || exit 1
  docker build -q -t nodeapp . || exit 1
  if command -v docker-compose >/dev/null 2>&1; then
    docker-compose up -d
  else
    docker compose up -d
  fi
  echo "--- Sentiment analyzer"
  cd "$APP/server/djangoapp/microservices" || exit 1
  docker build -q -t senti_analyzer . || exit 1
  docker rm -f senti >/dev/null 2>&1
  docker run -d --name senti -p 5050:5000 senti_analyzer
  wait_http "http://localhost:3030/" 60 && echo "express up" || echo "EXPRESS NOT UP"
  wait_http "http://localhost:5050/" 60 && echo "sentiment up" || echo "SENTIMENT NOT UP"
  curl -s "http://localhost:3030/fetchDealers/Kansas"; echo
  curl -s "http://localhost:5050/analyze/Fantastic%20services"; echo
  echo "public URLs to open once: ${BACKEND}/  and  ${SENTI}"
}

stage2() {
  cd "$APP/server" || exit 1
  printf 'backend_url=%s\nsentiment_analyzer_url=%s\n' "$BACKEND" "$SENTI" > djangoapp/.env
  cat djangoapp/.env
  cd frontend || exit 1
  npm install --no-audit --no-fund --loglevel=error && npm run build 2>&1 | tail -5
  find build -maxdepth 1 | head -4
}

stage3() {
  cd "$APP/server" || exit 1
  kubectl delete deployment dealership --ignore-not-found
  NS=$(ibmcloud cr namespaces 2>/dev/null | grep sn-labs- | head -1 | tr -d ' \r')
  [ -n "$NS" ] || NS="${SN_ICR_NAMESPACE:-}"
  echo "namespace: $NS"
  [ -n "$NS" ] || { echo "NO NAMESPACE FOUND"; exit 1; }
  docker build -q -t "us.icr.io/$NS/dealership" . || exit 1
  docker push "us.icr.io/$NS/dealership" | tail -3
  sed "s#us.icr.io/your-name-space/dealership:latest#us.icr.io/$NS/dealership:latest#" deployment.yaml > /tmp/deployment.yaml
  kubectl apply -f /tmp/deployment.yaml
  kubectl set env deployment/dealership \
    "DJANGO_ALLOWED_HOSTS=${LABUSER}-8000.${LABHOST}" \
    "DJANGO_CSRF_TRUSTED_ORIGINS=https://${LABUSER}-8000.${LABHOST}"
  kubectl rollout status deployment/dealership --timeout=180s
  pkill -f "kubectl port-forward" 2>/dev/null
  nohup kubectl port-forward deployment.apps/dealership 8000:8000 > "$ANS/portforward.log" 2>&1 &
  sleep 5
  wait_http "http://localhost:8000/" 30 && echo "django up" || echo "DJANGO NOT UP"
}

stage4() {
  echo "$FRONT" > "$ANS/deploymentURL"
  echo "deploymentURL: $(cat "$ANS/deploymentURL")"
  for p in / /about/ /contact/ /dealers/ /djangoapp/get_dealers/Kansas /djangoapp/get_cars; do
    printf '%s -> ' "$p"; curl -s -m 20 -o /dev/null -w '%{http_code}\n' "http://localhost:8000$p"
  done
  curl -s -m 30 "http://localhost:8000/djangoapp/reviews/dealer/15" | head -c 200; echo
  kubectl get pods
  cd "$ANS" || exit 1
  pkill -f "http.server 9000" 2>/dev/null
  nohup python3 -m http.server 9000 >/dev/null 2>&1 &
  echo "answers served at $(url 9000)/"
}

case "$STAGE" in
  1) stage1 ;;
  2) stage2 ;;
  3) stage3 ;;
  4) stage4 ;;
  *) echo "usage: bash labrun.sh 1|2|3|4" ;;
esac
