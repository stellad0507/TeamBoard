from django.core.management.base import BaseCommand
from django.db import transaction

from api.models import KBEntry

ENTRIES = [
    ("database", "What is select_related in Django ORM?",
     "select_related performs a SQL JOIN and fetches related ForeignKey and OneToOne objects in the same query, avoiding N+1 queries."),
    ("database", "What is prefetch_related and how does it differ from select_related?",
     "prefetch_related runs a separate query per relationship and joins in Python, so it also works for many-to-many and reverse relations."),
    ("database", "How does transaction.atomic() work?",
     "transaction.atomic() wraps a block in a database transaction. If an exception leaves the block, every change made inside it is rolled back."),
    ("database", "What is a database index?",
     "An index is a data structure that speeds up lookups on a column at the cost of extra storage and slower writes."),
    ("framework", "When should I use Q objects?",
     "Use Q objects in the Django ORM when a query needs OR or NOT logic, for example searching two fields with icontains."),
    ("framework", "How do Django signals work?",
     "Signals let code react to events such as post_save. Connect receivers in AppConfig.ready() so they are registered once."),
    ("framework", "What is a serializer in Django REST framework?",
     "A serializer validates incoming data and converts model instances to and from JSON."),
    ("api", "What is a JWT token?",
     "A JSON Web Token is a signed, self-contained credential. The server verifies the signature to trust the claims, which is the basis of JWT authentication."),
    ("api", "What is the difference between authentication and authorization?",
     "Authentication proves who is making a request. Authorization decides what that caller is allowed to do."),
    ("api", "What does a REST API status code 401 mean compared to 403?",
     "401 means the request lacks valid authentication. 403 means the caller is known but not permitted."),
    ("cloud", "What is a Docker container?",
     "A container packages an application with its dependencies and runs it in an isolated process, so it behaves the same on any host."),
    ("cloud", "What is horizontal scaling?",
     "Horizontal scaling adds more instances behind a load balancer; it works best when the API is stateless, for example with JWT authentication."),
    ("general", "Why keep secrets in a .env file?",
     "It keeps credentials such as database passwords out of source control. Commit a .env.example with placeholders instead."),
]


class Command(BaseCommand):
    help = "Seed the knowledge base. Safe to run more than once."

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for category, question, answer in ENTRIES:
            _, was_created = KBEntry.objects.get_or_create(
                question=question,
                defaults={"answer": answer, "category": category},
            )
            created += was_created
        self.stdout.write(
            self.style.SUCCESS(f"Added {created} entries ({KBEntry.objects.count()} total).")
        )
