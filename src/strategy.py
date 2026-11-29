"""Bengaluru planning assumptions and scenario engine."""
import math

BETS = [
    {"key":"clubs", "name":"Club co-hosts", "budget":70000, "reach":6000, "confidence":.75},
    {"key":"crew", "name":"Bring your crew", "budget":45000, "reach":4000, "confidence":.55},
    {"key":"activation", "name":"Arrival reminders", "budget":40000, "reach":0, "confidence":.85},
    {"key":"ambassadors", "name":"Campus ambassadors", "budget":80000, "reach":5000, "confidence":.65},
    {"key":"paid", "name":"High-intent paid", "budget":35000, "reach":2000, "confidence":.45},
]

def presets():
    common = dict(budget=300000, capacity=3200, owned_reach=16000, target=2724)
    result = {}
    for name, reg, show, lift, overlap, walk in [
        ("Conservative", .11, .60, .02, .35, 40),
        ("Base", .125, .68, .04, .20, 60),
        ("Stretch", .14, .72, .06, .20, 85),
    ]:
        result[name] = dict(common, registration_rate=reg, attendance_rate=show,
                            activation_lift=lift, overlap=overlap, walk_ins=walk,
                            allocations={b["key"]: b["budget"] for b in BETS},
                            growth={b["key"]: 1.0 for b in BETS})
    return result

def simulate(budget, capacity, owned_reach, target, registration_rate, attendance_rate,
             activation_lift, overlap, walk_ins, allocations, growth):
    """Return expected demand capped at two-day inventory. Rates are fractions."""
    keys = {bet["key"] for bet in BETS}
    if set(allocations) != keys or set(growth) != keys:
        raise ValueError("Provide one allocation and growth multiplier per initiative.")
    values = [budget, capacity, owned_reach, target, walk_ins, registration_rate,
              attendance_rate, activation_lift, overlap, *allocations.values(), *growth.values()]
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and v >= 0 for v in values):
        raise ValueError("Enter finite, nonnegative numbers.")
    if any(x > 1 for x in [registration_rate, attendance_rate, activation_lift, overlap]):
        raise ValueError("Probabilities must be between zero and one.")
    if capacity < 1 or int(capacity) != capacity:
        raise ValueError("Two-day ticket capacity must be a positive whole number.")
    allocated = sum(allocations.values())
    if allocated > budget:
        raise ValueError(f"Allocations exceed the available budget by INR {allocated-budget:,.0f}.")
    contribution = {}
    gross_reach = 0.0
    lift = 0.0
    for bet in BETS:
        key = bet["key"]
        ratio = allocations[key] / bet["budget"]
        # Half marginal response after the pilot budget.
        response = (min(ratio, 1) + .5 * max(0, ratio - 1)) * growth[key]
        gross_reach += bet["reach"] * response
        contribution[key] = bet["reach"] * response * (1-overlap) * registration_rate * attendance_rate
        if key == "activation":
            lift = activation_lift * response
    if attendance_rate + lift > 1:
        raise ValueError("Funded show-up probability exceeds 100%.")
    reach = owned_reach + gross_reach * (1-overlap)
    regs = reach * registration_rate
    contribution["activation"] = regs * lift
    def nearest(value):
        return math.floor(value + .5)
    uncapped = nearest(regs * (attendance_rate + lift) + walk_ins)
    attendees = min(uncapped, int(capacity))
    floor = min(nearest(owned_reach * registration_rate * attendance_rate + walk_ins), int(capacity))
    return dict(attendees=attendees, uncapped=uncapped, registrations=nearest(regs),
                incremental=attendees-floor, reach=nearest(reach), attributed_floor=floor,
                cost_per_attendee=allocated/attendees if attendees else None,
                gap=max(0, target-attendees), capacity_utilization=attendees/capacity,
                allocated=allocated, remaining=budget-allocated, details=contribution,
                overflow=uncapped-attendees, show_up=attendance_rate+lift)
