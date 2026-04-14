"""
Views for the users app.

Views are intentionally thin — they validate input via serializers,
hand off to a Service, and return the result.  All business logic
lives in apps/users/services.py.
"""

from django.contrib.auth import get_user_model
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import ProfileUpdateSerializer, RegisterSerializer, UserSerializer
from .services import RegisterUserService

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/

    Delegates to RegisterUserService which encapsulates:
      - uniqueness validation
      - password hashing
      - JWT token issuance

    The view itself only handles HTTP: read input, call service, write response.
    """

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        service = RegisterUserService(
            username=data["username"],
            email=data["email"],
            password=data["password"],
        )
        result = service.execute()

        return Response(
            {
                "success": True,
                "message": "Account created successfully.",
                "user": UserSerializer(result["user"]).data,
                "tokens": result["tokens"],
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """
    POST /api/auth/login/

    Standard SimpleJWT login — accepts email + password, returns access + refresh.
    """

    permission_classes = [AllowAny]


class ProfileView(generics.RetrieveUpdateAPIView):
    """
    GET  /api/auth/me/   — retrieve own profile
    PATCH /api/auth/me/  — update own profile
    """

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return ProfileUpdateSerializer
        return UserSerializer

    def get_object(self) -> User:
        return self.request.user
