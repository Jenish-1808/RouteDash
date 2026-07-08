from django.contrib.auth import get_user_model


def sync_django_user_from_profile(custom_user, password=None):
    """Ensure a Django auth.User shadow record exists for PostgreSQL users."""
    User = get_user_model()
    user_id = custom_user["id"]
    email = custom_user["email"]

    User.objects.filter(username=email).exclude(id=user_id).delete()

    defaults = {
        "username": email,
        "email": email,
    }
    if password:
        defaults["password"] = password

    django_user, created = User.objects.update_or_create(
        id=user_id,
        defaults=defaults,
    )

    if not created and password and django_user.password != password:
        django_user.password = password
        django_user.save(update_fields=["password"])

    django_user.role = custom_user.get("role")
    django_user.full_name = custom_user.get("full_name")
    return django_user
