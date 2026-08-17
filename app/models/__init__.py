"""
Import all models here so Alembic's autogenerate can discover them
via Base.metadata, and so relationship() string references resolve correctly.
"""
from app.models.user import User, UserRole  # noqa
from app.models.service import Service, ServiceStatus  # noqa
from app.models.availability import ProviderAvailability, AvailabilityStatus  # noqa
from app.models.booking import Booking, BookingStatus  # noqa
from app.models.payment import Payment, PaymentMethod, PaymentStatus  # noqa
from app.models.review import Review  # noqa
from app.models.notification import Notification, NotificationType  # noqa
from app.models.uploaded_file import UploadedFile, FileCategory  # noqa
