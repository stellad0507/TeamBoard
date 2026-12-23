from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

from .models import KBEntry, QueryLog
from .permissions import IsAdminUser
from .serializers import (
    KBEntrySerializer,
    LoginSerializer,
    QuerySerializer,
    RegisterSerializer,
)


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            with transaction.atomic():
                # The post_save signal creates the Company and its api_key.
                user = User.objects.create_user(
                    username=data["username"],
                    email=data["email"],
                    password=data["password"],
                )
                company = user.company
                company.company_name = data["company_name"]
                company.save(update_fields=["company_name"])
        except IntegrityError:
            # Two requests raced for the same username.
            return Response(
                {"username": ["Username already exists."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "username": user.username,
                "company_name": company.company_name,
                "api_key": company.api_key,
                "access": str(AccessToken.for_user(user)),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(request, **serializer.validated_data)
        company = getattr(user, "company", None)
        if company is None:  # bad credentials, or a user with no company profile
            return Response(
                {"error": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            {
                "access": str(AccessToken.for_user(user)),
                "company_name": company.company_name,
                "api_key": company.api_key,
            }
        )


class KBQueryView(APIView):
    def post(self, request):
        serializer = QuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        search_term = serializer.validated_data["search"]
        company = request.user.company  # from the token, never from the body

        # The search and its usage log succeed or fail together.
        with transaction.atomic():
            entries = list(
                KBEntry.objects.filter(
                    Q(question__icontains=search_term)
                    | Q(answer__icontains=search_term)
                ).order_by("id")
            )
            QueryLog.objects.create(
                company=company,
                search_term=search_term,
                results_count=len(entries),
            )

        return Response(
            {
                "search": search_term,
                "count": len(entries),
                "results": KBEntrySerializer(entries, many=True).data,
            }
        )


class UsageSummaryView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        total = QueryLog.objects.aggregate(total=Count("id"))["total"]
        active = QueryLog.objects.values("company").distinct().count()
        top_terms = (
            QueryLog.objects.values("search_term")
            .annotate(count=Count("id"))
            .order_by("-count")[:5]
        )
        return Response(
            {
                "total_queries": total,
                "active_companies": active,
                "top_search_terms": list(top_terms),
            }
        )
