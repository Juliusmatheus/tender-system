from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


User = get_user_model()


class Command(BaseCommand):
    help = "Promote an existing user to staff/superuser and set role=ADMIN."

    def add_arguments(self, parser):
        parser.add_argument("username", type=str, help="Username to promote.")
        parser.add_argument(
            "--no-superuser",
            action="store_true",
            help="Only set is_staff=True (do not set is_superuser).",
        )

    def handle(self, *args, **options):
        username = options["username"]
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist as exc:
            raise CommandError(f'User "{username}" not found') from exc

        user.is_staff = True
        if not options["no_superuser"]:
            user.is_superuser = True

        # Set platform role as well (does not control Django admin access by itself)
        if hasattr(User, "Role"):
            user.role = User.Role.ADMIN

        user.save(update_fields=["is_staff", "is_superuser", "role"])

        self.stdout.write(self.style.SUCCESS(f'Promoted "{username}" to admin (staff={user.is_staff}, superuser={user.is_superuser}).'))


