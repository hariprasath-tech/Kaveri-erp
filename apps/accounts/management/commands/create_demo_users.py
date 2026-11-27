"""
Management command to create demo users and roles idempotently.
Only executes when DEMO_MODE=True or when --force is provided.
"""

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from apps.accounts.groups import ensure_roles_exist

DEMO_USERS = [
    {
        "username": "salesman_a",
        "role": "salesman",
        "first_name": "Salesman",
        "last_name": "A",
    },
    {
        "username": "salesman_b",
        "role": "salesman",
        "first_name": "Salesman",
        "last_name": "B",
    },
    {
        "username": "admin_user",
        "role": "admin_desk",
        "first_name": "Factory",
        "last_name": "Admin",
    },
    {
        "username": "production",
        "role": "production",
        "first_name": "Production",
        "last_name": "Supervisor",
    },
    {
        "username": "accountant",
        "role": "accountant",
        "first_name": "Chartered",
        "last_name": "Accountant",
    },
    {
        "username": "owner",
        "role": "owner",
        "first_name": "Factory",
        "last_name": "Owner",
    },
]

DEMO_PASSWORD = "Demo@1234"


class Command(BaseCommand):
    help = "Idempotently creates standard demo users and roles for Kaveri Foods ERP."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Force creation even if DEMO_MODE is False.",
        )

    def handle(self, *args, **options):
        is_demo = getattr(settings, "DEMO_MODE", False) or options["force"]
        if not is_demo:
            self.stdout.write(
                self.style.WARNING("DEMO_MODE is False. Skipping demo user creation.")
            )
            return

        self.stdout.write("Ensuring standard ERP groups exist...")
        groups = ensure_roles_exist()

        created_count = 0
        updated_count = 0

        for user_data in DEMO_USERS:
            username = user_data["username"]
            role_name = user_data["role"]
            group = groups[role_name]

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": user_data["first_name"],
                    "last_name": user_data["last_name"],
                    "email": f"{username}@kaverifoods.local",
                },
            )

            if created or options.get("force") or not user.check_password(DEMO_PASSWORD):
                user.set_password(DEMO_PASSWORD)
                user.save()

            if not user.is_active:
                user.is_active = True
                user.save()

            if group not in user.groups.all():
                user.groups.add(group)

            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f"Created demo user: {username} ({role_name})")
                )
            else:
                updated_count += 1
                self.stdout.write(f"Updated demo user: {username} ({role_name})")

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo user setup complete: {created_count} created, {updated_count} verified. "
                f"Password for all: {DEMO_PASSWORD}"
            )
        )
