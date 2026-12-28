from django.shortcuts import render
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Booking, MenuItem
from .permissions import IsOwnerOrStaff, IsStaffOrReadOnly
from .serializers import BookingSerializer, MenuItemSerializer


def home(request):
    """Serves the static HTML landing page for Little Lemon."""
    return render(request, 'index.html')


class MenuItemsView(generics.ListCreateAPIView):
    """List menu items (public) or add a new one (staff only).

    Supports `?search=`, `?ordering=price` / `-price`, and `?title=` / `?price=` filters.
    """

    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [IsStaffOrReadOnly]
    filterset_fields = ['title', 'price']
    ordering_fields = ['price', 'inventory']
    search_fields = ['title']


class SingleMenuItemView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [IsStaffOrReadOnly]


class BookingViewSet(viewsets.ModelViewSet):
    """List, create, retrieve, update and delete table bookings.

    Every action requires a token. Customers only see and manage their own
    bookings; staff can see and manage all of them.
    """

    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    filterset_fields = ['booking_date']
    ordering_fields = ['booking_date', 'no_of_guests']
    search_fields = ['name']

    def get_queryset(self):
        qs = Booking.objects.select_related('user')
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
