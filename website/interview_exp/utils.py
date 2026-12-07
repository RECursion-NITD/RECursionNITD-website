from django.db.models import Q

from interview_exp.models import Experiences


def get_visible_experiences(user):
    """
    Return the Experiences queryset visible to `user`.

    Anonymous users see only Approved experiences; authenticated regular users
    (role '3' or missing profile) also see their own submissions; members and
    superusers see all experiences.
    """
    qs = Experiences.objects.all()
    if not user or not user.is_authenticated:
        return qs.filter(verification_Status="Approved")
    profile = getattr(user, "profile", None)
    if profile is None or profile.role == "3":
        return qs.filter(Q(user=user) | Q(verification_Status="Approved"))
    return qs
