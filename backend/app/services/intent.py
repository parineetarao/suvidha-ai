"""
Decides whether a message actually asks for schemes. "my name is Rahul", "hello" or gibberish contain
nothing to search for, so the UI should ask for more details instead of showing unrelated schemes.
"""
from app.services.rule_profile import request_text

NEEDS_DETAILS_EN = (
    "I could not find a request for schemes in that message. Please tell me a little about yourself or "
    "what help you need, for example your age, state, occupation, or whether you are a student, farmer, "
    "woman, widow, senior citizen or person with a disability."
)


def needs_details_pure(query, audience, pinned):
    """True when the message gives us nothing to search for.
    audience: match_spec.has_audience of the profile. pinned: the query names a scheme."""
    if pinned:
        return False
    if not request_text(query):      # only a greeting, a name, numbers or signs, whatever the extractor guessed
        return True
    return not audience
