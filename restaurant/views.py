from django.shortcuts import render
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly

from .models import Booking, MenuItem
from .serializers import BookingSerializer, MenuItemSerializer


def home(request):
    """Serves the static HTML landing page for Little Lemon."""
    return render(request, 'index.html')


class MenuItemsView(generics.ListCreateAPIView):
    """List menu items (public) or add a new one (token required).

    Supports `?search=`, `?ordering=price` / `-price`, and `?title=` / `?price=` filters.
    """

    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_fields = ['title', 'price']
    ordering_fields = ['price', 'inventory']
    search_fields = ['title']


class SingleMenuItemView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class BookingViewSet(viewsets.ModelViewSet):
    """List, create, retrieve, update and delete table bookings.

    Bookings contain customer names, so every action requires a token.
    """

    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['booking_date']
    ordering_fields = ['booking_date', 'no_of_guests']
    search_fields = ['name']
