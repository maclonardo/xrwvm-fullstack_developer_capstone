from django.http import JsonResponse
from django.contrib.auth.models import User
from django.contrib.auth import logout, login, authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
import logging
import json
from django.views.decorators.csrf import csrf_exempt
from .populate import initiate
from .models import CarMake, CarModel
from .restapis import get_request, analyze_review_sentiments, post_review


# Get an instance of a logger
logger = logging.getLogger(__name__)


# Create a `login_request` view to handle sign in request
@csrf_exempt
def login_user(request):
    # Get username and password from the JSON request body
    try:
        data = json.loads(request.body)
        username = data['userName']
        password = data['password']
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"error": "Invalid request"}, status=400)
    # Try to check if provide credential can be authenticated
    user = authenticate(username=username, password=password)
    data = {"userName": username}
    if user is not None:
        # If user is valid, call login method to login current user
        login(request, user)
        data = {"userName": username, "status": "Authenticated"}
    return JsonResponse(data)


# Create a `logout_request` view to handle sign out request
def logout_request(request):
    logout(request)  # Terminate the user session
    data = {"userName": ""}  # Return an empty username
    return JsonResponse(data)


# Create a `registration` view to handle sign up request
@csrf_exempt
def registration(request):
    try:
        data = json.loads(request.body)
        username = data['userName']
        password = data['password']
        first_name = data['firstName']
        last_name = data['lastName']
        email = data['email']
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"error": "Invalid request"}, status=400)
    username_exist = False
    try:
        # Check if user already exists
        User.objects.get(username=username)
        username_exist = True
    except User.DoesNotExist:
        # If not, simply log this is a new user
        logger.debug("{} is new user".format(username))

    if not username_exist:
        # Enforce Django's password policy before creating the user
        try:
            validate_password(password, user=User(
                username=username, first_name=first_name,
                last_name=last_name, email=email))
        except ValidationError as err:
            return JsonResponse(
                {"userName": username, "error": " ".join(err.messages)})
        # Create user in auth_user table
        user = User.objects.create_user(
            username=username, first_name=first_name, last_name=last_name,
            password=password, email=email)
        # Login the user and redirect to list page
        login(request, user)
        data = {"userName": username, "status": "Authenticated"}
        return JsonResponse(data)
    data = {"userName": username, "error": "Already Registered"}
    return JsonResponse(data)


# Update the `get_dealerships` view to return the list of dealerships,
# optionally filtered by state
def get_dealerships(request, state="All"):
    if state == "All":
        endpoint = "/fetchDealers"
    else:
        endpoint = "/fetchDealers/" + state
    dealerships = get_request(endpoint)
    return JsonResponse({"status": 200, "dealers": dealerships})


# Create a `get_dealer_reviews` view to return the reviews of a dealer,
# each one annotated with its sentiment
def get_dealer_reviews(request, dealer_id):
    # if dealer id has been provided
    if dealer_id:
        endpoint = "/fetchReviews/dealer/" + str(dealer_id)
        reviews = get_request(endpoint)
        for review_detail in reviews:
            response = analyze_review_sentiments(review_detail['review'])
            print(response)
            # Fall back to neutral if the sentiment service is unavailable
            review_detail['sentiment'] = (
                (response or {}).get('sentiment', 'neutral'))
        return JsonResponse({"status": 200, "reviews": reviews})
    return JsonResponse({"status": 400, "message": "Bad Request"})


# Create a `get_dealer_details` view to return the dealer details
def get_dealer_details(request, dealer_id):
    if dealer_id:
        endpoint = "/fetchDealer/" + str(dealer_id)
        dealership = get_request(endpoint)
        return JsonResponse({"status": 200, "dealer": dealership})
    return JsonResponse({"status": 400, "message": "Bad Request"})


# Create an `add_review` view to submit a review
# Note: csrf_exempt mirrors the lab design (the React pages send no CSRF
# token). The review is built from an allowlist and the reviewer name is
# taken from the logged-in user, so a client cannot post as someone else.
@csrf_exempt
def add_review(request):
    if request.user.is_anonymous is False:
        try:
            data = json.loads(request.body)
            name = request.user.get_full_name() or request.user.username
            review = {
                "name": name,
                "dealership": int(data['dealership']),
                "review": str(data['review']),
                "purchase": bool(data.get('purchase', False)),
                "purchase_date": str(data['purchase_date']),
                "car_make": str(data['car_make']),
                "car_model": str(data['car_model']),
                "car_year": int(data['car_year']),
            }
            post_review(review)
            return JsonResponse({"status": 200})
        except (KeyError, ValueError, TypeError):
            return JsonResponse(
                {"status": 400, "message": "Invalid review details"})
        except Exception:
            return JsonResponse(
                {"status": 401, "message": "Error in posting review"})
    return JsonResponse({"status": 403, "message": "Unauthorized"})


# Return every car make and model (seeds the tables on first use)
def get_cars(request):
    count = CarMake.objects.filter().count()
    print(count)
    if count == 0:
        initiate()
    car_models = CarModel.objects.select_related('car_make')
    cars = []
    for car_model in car_models:
        cars.append({
            "CarModel": car_model.name,
            "CarMake": car_model.car_make.name,
        })
    return JsonResponse({"CarModels": cars})
