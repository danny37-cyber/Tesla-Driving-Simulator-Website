from drafter import *
from dataclasses import dataclass
from random import randint

set_site_information(
    author="Danny Bosma",
    description="Tesla Driving Simulator",
    sources="ChatGPT",
    planning=["brainstorm.pdf", "design.pdf"],
    links=["https://github.com/danny37-cyber/Tesla-Driving-Simulator"]
)
hide_debug_information()
set_website_framed(False)

@dataclass
class Car:
    name: str
    max_range: int
    efficiency: float
    miles_driven: int
    range_remaining: float
    price: int

@dataclass
class Location:
    name: str
    price_to_attend: int
    mile_marker: int

@dataclass
class State:
    car: Car
    location: Location
    total_money_spent: float
    money_spent_charging: float
    user_balance: float
    vehicles: list[Car]
    locations: list[Location]
    visited_locations: list[Location]
    current_mile_marker: float
    car_color: str
    damage: float
    battery_used: float

GAS_PRICE_MULTIPLIER = 3
GAS_CAR_MPG = 30
CHARGING_PRICE = 0.20

VEHICLES = [Car("Model S", 380, 1.6, 0, 380, 75000),
            Car("Model 3", 330, 1.8, 0, 330, 35000),
            Car("Model X", 350, 1.4, 0, 350, 80000),
            Car("Model Y", 320, 1.6, 0, 320, 40000)]

LOCATIONS = [Location("The Car Dealer🚘", 0, 0),
             Location("The Beach⛱️", 20, 25),
             Location("The Store🛍️", 75, 50),
             Location("Charger⚡️", 0, 75),
             Location("Disney World🐭", 1000, 100),
             Location("The Restaurant🍔", 120, 125),
             Location("The Club🪩", 180, 175),
             Location("Home🏡", 0, 200)]

@route
def index(state: State) -> Page:
    """Ask the user to enter a starting budget."""
    return Page(state, ["Tesla Driving Simulator\n",
                        "Buy a Tesla, drive to destinations, and compare energy costs.", "\n",
                        "Hint: enough money to buy a new Tesla vehicle. Cars cost $35,000–$80,000.", "\n",
                        "Suggested budget: $100,000. Enter whole dollars without commas:",
                        TextBox("budget"), "\n", Button("Submit", "display_vehicle_options")])

@route
def display_vehicle_options(state: State, budget: str) -> Page:
    """Show the cars the user can afford."""
    if budget.isascii() and budget.isdigit() and len(budget) <= 12:
        state.user_balance = int(budget)
    else:
        return Page(state, ["Enter a valid whole-dollar budget.", Button("Try again", "index")])
    cars_can_buy = []
    for vehicle in state.vehicles:
        if state.user_balance >= vehicle.price:
            cars_can_buy.append(vehicle.name + " ($" + str(vehicle.price) + ")")
    if len(cars_can_buy) == 0:
        return Page(state, ["You cannot afford a Tesla yet.", Button("Back", "index")])
    return Page(state, ["Select a Tesla to test:",
                        RadioButtonGroup("selected", cars_can_buy), "\n",
                        "Choose a color (cosmetic only):", RadioButtonGroup("color", ["White", "Black", "Red", "Blue", "Silver"]), "\n",
                        Button("Submit", "select_vehicle")])

@route
def select_vehicle(state: State, selected: str, color: str) -> Page:
    """Purchase the chosen car and open the map."""
    for vehicle in state.vehicles:
        if selected == vehicle.name + " ($" + str(vehicle.price) + ")" and state.user_balance >= vehicle.price:
            state.car_color = color
            if color not in ["White", "Black", "Red", "Blue", "Silver"]:
                state.car_color = "White"
            # Make a new car so driving does not change the catalog car.
            state.car = Car(vehicle.name, vehicle.max_range, vehicle.efficiency,
                            0, vehicle.max_range, vehicle.price)
            state.user_balance -= vehicle.price
            state.total_money_spent += vehicle.price
            return update_map(state)
    return Page(state, ["Car not available.", Button("Back", "index")])

def gasoline_cost_avoided(state: State) -> float:
    """Estimate gas spending avoided using a 30 MPG gasoline car."""
    return state.car.miles_driven / GAS_CAR_MPG * GAS_PRICE_MULTIPLIER


def energy_savings_text(state: State) -> str:
    """Explain whether electricity cost less or more than gasoline."""
    difference = gasoline_cost_avoided(state) - state.battery_used * CHARGING_PRICE
    if difference >= 0:
        return "Net energy-cost savings: $" + str(round(difference, 2))
    else:
        return "Extra energy cost: $" + str(round(abs(difference), 2))


@route
def show_stats(state: State) -> Page:
    """Display the driving and spending statistics."""
    return Page(state, [
        "Total money spent (car, visits, upgrades, charging, repairs, towing): $" +
        str(round(state.total_money_spent, 2)), "\n",
        "Gasoline cost avoided: $" + str(round(gasoline_cost_avoided(state), 2)), "\n",
        "Charging payments: $" + str(round(state.money_spent_charging, 2)), "\n",
        "Estimated electricity used (including initial battery): $" + str(round(state.battery_used * CHARGING_PRICE, 2)), "\n",
        energy_savings_text(state), "\n",
        "Total miles driven: " + str(round(state.car.miles_driven, 2)), "\n",
        "Places visited: " + str(len(state.visited_locations)), "\n",
        Button("Close", "update_map")
    ])


@route
def show_final_stats(state: State) -> Page:
    """Show the final statistics and a simple energy-cost recommendation."""
    savings = gasoline_cost_avoided(state) - state.battery_used * CHARGING_PRICE
    if state.car.miles_driven > 100 and savings > 20:
        recommendation = "Based on this simulation, the Tesla looks worthwhile."
    else:
        recommendation = "This simulation does not show enough savings to recommend buying."
    return Page(state, [
        "Total money spent (car, visits, upgrades, charging, repairs, towing): $" +
        str(round(state.total_money_spent, 2)), "\n",
        "Gasoline cost avoided: $" + str(round(gasoline_cost_avoided(state), 2)), "\n",
        "Charging payments: $" + str(round(state.money_spent_charging, 2)), "\n",
        "Estimated electricity used (including initial battery): $" + str(round(state.battery_used * CHARGING_PRICE, 2)), "\n",
        energy_savings_text(state), "\n",
        "Total miles driven: " + str(round(state.car.miles_driven, 2)), "\n",
        "FINAL RECOMMENDATION: " + recommendation, "\n",
        "This is a simplified energy comparison, not a full vehicle ownership cost analysis. Random crashes are fictional, not safety statistics.", "\n",
        Button("Back", "update_map")
    ])


@route
def update_balance(state: State, added: str) -> Page:
    """Add money to the user's balance."""
    if added.isascii() and added.isdigit() and len(added) <= 12 and int(added) > 0:
        state.user_balance += int(added)
    else:
        return Page(state, ["Enter a positive whole-dollar amount.", Button("Try again", "open_settings")])
    return Page(state, ["Funds added!\n", "New balance: $" + str(round(state.user_balance, 2)), "\n",
                        Button("Close", "update_map")])

@route
def open_settings(state: State) -> Page:
    """Show the balance and a field for adding funds."""
    return Page(state, ["Current balance: $" + str(round(state.user_balance, 2)), "\n", "\n",
                        "Add funds: $", TextBox("added"), "\n",
                        Button("Confirm", "update_balance"),
                        Button("Cancel", "update_map")])

@route
def increase_efficiency(state: State, choice: str) -> Page:
    """Purchase a vehicle efficiency upgrade."""
    if choice == "tires":
        price = 800
        improvement = 0.3
    elif choice == "spoiler":
        price = 1000
        improvement = 0.4
    else:
        return display_upgrade_shop(state)
    if state.user_balance < price:
        return Page(state, ["Insufficient balance!\n", Button("Back", "display_upgrade_shop")])
    state.car.efficiency += improvement
    state.user_balance -= price
    state.total_money_spent += price
    return Page(state, ["Upgrade added!\n", "New efficiency multiplier: " + str(round(state.car.efficiency, 2)), "\n",
                        Button("Close", "update_map")])

@route
def display_upgrade_shop(state: State) -> Page:
    """Display the available car upgrades."""
    return Page(state, ["Higher efficiency means more road miles per battery unit.", "\n",
                        "Efficiency multiplier: " + str(round(state.car.efficiency, 2)), "\n",
                        "Tires add 0.3; spoiler adds 0.4. Upgrades can be purchased repeatedly in this simplified game.", "\n",
                        Button("Upgrade Tires ($800)", "increase_efficiency",
                               arguments={"choice": "tires"}),
                        Button("Upgrade Spoiler ($1000)", "increase_efficiency",
                               arguments={"choice": "spoiler"}),
                        Button("Back", "update_map")])

@route
def charging_station(state: State) -> Page:
    """Display the charging interface at the charging station."""
    if "Charger" not in state.location.name or state.current_mile_marker != state.location.mile_marker:
        return update_map(state)
    return Page(state, ["Tesla Charging Station\n",
                        "Battery units remaining: " + str(round(state.car.range_remaining, 2)), "\n",
                        "Battery capacity (units): " + str(state.car.max_range), "\n",
                        "Price per battery unit: $" + str(CHARGING_PRICE), "\n",
                        "Current balance: $" + str(round(state.user_balance, 2)), "\n",
                        "Enter whole battery units to add, or choose Fill Battery. Each unit provides " + str(round(state.car.efficiency, 2)) + " road miles.", "\n", TextBox("miles"), "\n",
                        Button("Charge", "charge_car"), Button("Fill Battery", "fill_battery"), Button("Leave", "update_map")])

@route
def charge_car(state: State, miles: str) -> Page:
    """Purchase more range if the user has enough money."""
    if "Charger" not in state.location.name or state.current_mile_marker != state.location.mile_marker:
        return update_map(state)
    if not miles.isascii() or not miles.isdigit() or len(miles) > 12:
        return Page(state, ["Enter positive whole battery units.", Button("Back", "charging_station")])
    return purchase_charge(state, int(miles))

@route
def fill_battery(state: State) -> Page:
    return purchase_charge(state, state.car.max_range - state.car.range_remaining)

def purchase_charge(state: State, miles_to_add: float) -> Page:
    if "Charger" not in state.location.name or state.current_mile_marker != state.location.mile_marker:
        return update_map(state)
    cost = round(miles_to_add * CHARGING_PRICE, 2)
    if miles_to_add <= 0:
        return Page(state, ["No charge requested or battery already full.", Button("Back", "charging_station")])
    if state.car.range_remaining + miles_to_add > state.car.max_range:
        return Page(state, ["Cannot exceed maximum range!",
                            Button("Back", "charging_station")])
    if state.user_balance < cost:
        return Page(state, ["Not enough money!", Button("Back", "charging_station")])
    state.car.range_remaining += miles_to_add
    state.user_balance -= cost
    state.money_spent_charging += cost
    state.total_money_spent += cost
    return Page(state, ["Charging successful!\n",
                        "Battery units added: " + str(round(miles_to_add, 2)), "\n",
                        "Charging cost: $" + str(round(cost, 2)), "\n",
                        "New range: " + str(round(state.car.range_remaining, 2)), "\n",
                        Button("Continue", "update_map")])

@route
def go(state: State, destination: str) -> Page:
    """Drive to a location, with a random chance of crashing."""
    # This route uses randint, so test the possible results manually.
    traveling_to = None
    for location in state.locations:
        if str(location.mile_marker) == destination:
            traveling_to = location
            break
    if traveling_to == None:
        return Page(state, ["Destination not found.", Button("Back", "update_map")])
    range_needed = abs(traveling_to.mile_marker - state.current_mile_marker)
    # Efficiency scales road miles per unit of rated battery range.
    if state.car.efficiency <= 0:
        return Page(state, ["Vehicle needs repair.", Button("Back", "update_map")])
    battery_needed = range_needed / state.car.efficiency
    if range_needed == 0:
        if "Charger" in traveling_to.name:
            return charging_station(state)
        return update_map(state)
    if state.user_balance < traveling_to.price_to_attend:
        return Page(state, ["Not enough money for this visit.", Button("Add funds", "open_settings"), Button("Back", "update_map")])
    if state.car.range_remaining < battery_needed:
        return Page(state, ["Not enough driving range. Charge before traveling.", Button("Back", "update_map")])
    crash_decider = 1
    if range_needed > 0:
        crash_decider = randint(1, 100)
    if crash_decider == 100:
        # A crash happens halfway along the road.
        distance_driven = range_needed / 2
        if traveling_to.mile_marker > state.current_mile_marker:
            state.current_mile_marker += distance_driven
        else:
            state.current_mile_marker -= distance_driven
        state.car.range_remaining -= distance_driven / state.car.efficiency
        state.battery_used += distance_driven / state.car.efficiency
        state.car.miles_driven += distance_driven
        loss = min(0.3, state.car.efficiency - 0.1)
        state.car.efficiency -= loss
        state.damage += loss
        return Page(state, ["You crashed!\n", "Miles traveled: " + str(distance_driven),
                            "New efficiency multiplier: " + str(round(state.car.efficiency, 2)),
                            Button("Close", "update_map"),
                            "Lower efficiency reduces how far you can drive on the same battery. Random crashes are fictional game events, not real Tesla safety data.",
                            Button("Repair ($500)", "repair_car")])
    state.car.range_remaining = max(0, state.car.range_remaining - battery_needed)
    state.battery_used += battery_needed
    state.car.miles_driven += range_needed
    state.user_balance -= traveling_to.price_to_attend
    state.total_money_spent += traveling_to.price_to_attend
    state.location = traveling_to
    state.current_mile_marker = traveling_to.mile_marker
    # The State list is meaningfully changed after visiting a new place.
    if traveling_to not in state.visited_locations:
        state.visited_locations.append(traveling_to)
    if "Charger" in traveling_to.name:
        return charging_station(state)
    return Page(state, ["You went to " + traveling_to.name + "\n",
                        "Miles traveled: " + str(range_needed), "\n",
                        "Range remaining: " + str(round(state.car.range_remaining, 2)), "\n",
                        "Money spent: $" + str(traveling_to.price_to_attend), "\n",
                        Button("Close", "update_map")])

@route
def repair_car(state: State) -> Page:
    if state.damage <= 0:
        return Page(state, ["No crash damage to repair.", Button("Back", "update_map")])
    if state.user_balance < 500:
        return Page(state, ["Repair costs $500.", Button("Add funds", "open_settings"), Button("Back", "update_map")])
    state.car.efficiency += state.damage
    state.damage = 0
    state.user_balance -= 500
    state.total_money_spent += 500
    return Page(state, ["Crash damage repaired. Efficiency restored.", Button("Back", "update_map")])

@route
def tow_to_charger(state: State) -> Page:
    if abs(state.current_mile_marker - 75) <= state.car.range_remaining * state.car.efficiency:
        return update_map(state)
    if state.user_balance < 150:
        return Page(state, ["Roadside assistance costs $150.", Button("Add funds", "open_settings"), Button("Back", "update_map")])
    state.user_balance -= 150
    state.total_money_spent += 150
    for location in state.locations:
        if location.mile_marker == 75:
            state.location = location
            state.current_mile_marker = 75
    return charging_station(state)

@route
def update_map(state: State) -> Page:
    """Show a dashboard and an ordered road map."""
    road_range = state.car.range_remaining * state.car.efficiency
    charger_distance = abs(state.current_mile_marker - 75)
    page_contents = [Header("Driving Dashboard"),
                     Text(state.car_color + " " + state.car.name), "\n",
                     Text("Driving range: " + str(round(road_range, 2)) + " miles"), "\n",
                     Text("Battery: " + str(round(100 * state.car.range_remaining / state.car.max_range, 1)) + "%"), "\n",
                     Text("Balance: $" + str(round(state.user_balance, 2))), "\n",
                     Text("Miles driven: " + str(round(state.car.miles_driven, 2))), "\n",
                     Text("Total spent: $" + str(round(state.total_money_spent, 2))), "\n",
                     Text("Efficiency multiplier: " + str(round(state.car.efficiency, 2))), "\n",
                     Text("Charger distance: " + str(round(charger_distance, 2)) + " miles"), "\n"]
    if charger_distance > road_range:
        page_contents.append(Text("WARNING: You cannot reach the charger. Use roadside assistance."))
        page_contents.append(Button("Tow to charger ($150)", "tow_to_charger"))
    elif road_range - charger_distance < 50:
        page_contents.append(Text("LOW RANGE: Visit the charger soon."))
    if state.damage > 0:
        page_contents.append(Button("Repair crash damage ($500)", "repair_car"))
    page_contents.append(Header("Road Map — choose a destination"))
    previous_marker = -1
    for location in state.locations:
        if previous_marker < state.current_mile_marker and state.current_mile_marker < location.mile_marker:
            page_contents.append(Text("🚗 Your car is at mile " + str(round(state.current_mile_marker, 2))))
            page_contents.append("\n")
        distance = abs(location.mile_marker - state.current_mile_marker)
        button_name = str(location.mile_marker) + " mi | " + location.name
        if distance == 0:
            button_name = "🚗 " + button_name + " (You are here)"
        else:
            button_name += " | " + str(round(distance, 2)) + " miles away | $" + str(location.price_to_attend)
            if distance > road_range:
                button_name += " (Out of range)"
            elif state.user_balance < location.price_to_attend:
                button_name += " (Not enough funds)"
            elif distance + abs(location.mile_marker - 75) > road_range:
                button_name += " (Charge first recommended)"
        page_contents.append(Button(button_name, "go", arguments={"destination": str(location.mile_marker)}))
        page_contents.append("\n")
        previous_marker = location.mile_marker
    if state.current_mile_marker == 75:
        page_contents.append(Button("Charge Vehicle", "charging_station"))
    page_contents.append(Header("More options"))
    page_contents.append(Button("Detailed Stats", "show_stats"))
    page_contents.append(Button("Add Funds", "open_settings"))
    page_contents.append(Button("Upgrade Shop", "display_upgrade_shop"))
    page_contents.append(Button("Finish Simulation", "show_final_stats"))
    return Page(state, page_contents)

initial = State(None, LOCATIONS[0], 0, 0, 0, [Car("Model S", 380, 1.6, 0, 380, 75000),
            Car("Model 3", 330, 1.8, 0, 330, 35000),
            Car("Model X", 350, 1.4, 0, 350, 80000),
            Car("Model Y", 320, 1.6, 0, 320, 40000)], [Location("The Car Dealer🚘", 0, 0),
             Location("The Beach⛱️", 20, 25),
             Location("The Store🛍️", 75, 50),
             Location("Charger⚡️", 0, 75),
             Location("Disney World🐭", 1000, 100),
             Location("The Restaurant🍔", 120, 125),
             Location("The Club🪩", 180, 175),
             Location("Home🏡", 0, 200)], [], 0, "White", 0, 0)
start_server(initial)
