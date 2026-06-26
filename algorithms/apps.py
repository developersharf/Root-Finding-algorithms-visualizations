from django.apps import AppConfig


class AlgorithmsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "algorithms"

    def ready(self) -> None:
        # Importing the methods package registers every concrete algorithm
        # in the central registry. This avoids circular-import gymnastics.
        from algorithms.methods import register_all  # noqa: F401

        register_all()
