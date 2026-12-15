from .models import CarMake, CarModel

# (make, description, country, founded, [(model, type, year), ...])
SEED = [
    ("NISSAN", "Japanese multinational known for the Leaf and the Altima.",
     "Japan", 1933,
     [("Pathfinder", "SUV", 2023), ("Qashqai", "SUV", 2023),
      ("XTRAIL", "SUV", 2023)]),
    ("Mercedes", "German luxury automaker known for engineering.",
     "Germany", 1926,
     [("A-Class", "SUV", 2023), ("C-Class", "SUV", 2023),
      ("E-Class", "SUV", 2023)]),
    ("Audi", "German premium brand and part of the Volkswagen Group.",
     "Germany", 1909,
     [("A4", "Sedan", 2023), ("A5", "Coupe", 2023),
      ("A6", "Sedan", 2023)]),
    ("Kia", "South Korean maker with a focus on value and design.",
     "South Korea", 1944,
     [("Sorrento", "SUV", 2023), ("Carnival", "SUV", 2023),
      ("Cerato", "Sedan", 2023)]),
    ("Toyota", "Japanese maker known for reliability.",
     "Japan", 1937,
     [("Camry", "Sedan", 2023), ("Corolla", "Sedan", 2023),
      ("Land Cruiser", "SUV", 2023)]),
]


def initiate():
    """Seed car makes and models the first time the app needs them."""
    if CarMake.objects.exists():
        return
    for name, description, country, founded, models in SEED:
        make = CarMake.objects.create(
            name=name, description=description,
            country=country, founded=founded)
        for model_name, car_type, year in models:
            CarModel.objects.create(
                car_make=make, name=model_name, type=car_type, year=year)
