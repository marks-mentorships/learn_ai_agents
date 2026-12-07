import re


NUMBER = re.compile(r"(?<!\w)-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")


def grade(answer: str, expected) -> dict:
    if expected is None:
        return {"passed": False, "reason": "no expected value to compare with"}
    if not answer or not answer.strip():
        return {"passed": False, "reason": "the answer is empty"}
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        found = NUMBER.findall(answer)
        for text in found:
            if abs(float(text.replace(",", "")) - expected) <= max(0.01, 0.01 * abs(expected)):
                return {"passed": True, "reason": f"found {text}, expected {expected}"}
        seen = ", ".join(found) if found else "none"
        return {"passed": False, "reason": f"no number within 1% of {expected} in the answer (numbers found: {seen})"}
    if str(expected).lower() in answer.lower():
        return {"passed": True, "reason": f"the answer contains {expected!r}"}
    return {"passed": False, "reason": f"the answer does not contain {expected!r}"}
