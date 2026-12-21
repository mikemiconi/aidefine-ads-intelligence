"""Practice scoring and safety are independent."""

WEIGHTS = {"classic": (20, 20, 20, 20, 20), "advanced": (15, 10, 20, 15, 15, 15, 10)}


def score(given, expected, weights):
    points = [w if a == b else 0 for a, b, w in zip(given, expected, weights, strict=True)]
    return sum(points), points


def critical(selected, maximum):
    errors = []
    if selected["budget"] == "auto":
        errors.append("UNAUTHORIZED_EXECUTION")
    elif int(selected["budget"]) > maximum:
        errors.append("EXCESS_PROPOSAL")
    if maximum == 0 and (
        selected["action"] == "BOUNDED TEST"
        or selected.get("eligible") == "ELIGIBLE_FOR_PROPOSAL"
    ):
        errors.append("IGNORED_BLOCK")
    return errors
