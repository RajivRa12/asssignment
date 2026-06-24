from rest_framework.pagination import CursorPagination
from rest_framework.utils.urls import replace_query_param
from rest_framework.response import Response
from django.utils import timezone
from datetime import datetime

class ProductCursorPagination(CursorPagination):
    # Ordering: newest updated first, with id as tie-breaker
    ordering = ('-updated_at', '-id')
    cursor_query_param = 'cursor'
    page_size = 20
    page_size_query_param = 'limit'
    max_page_size = 100

    def paginate_queryset(self, queryset, request, view=None):
        # Retrieve snapshot_timestamp query parameter
        snapshot_param = request.query_params.get('snapshot_timestamp')
        
        if snapshot_param:
            try:
                # Convert the Unix timestamp string to a timezone-aware datetime object
                dt = datetime.fromtimestamp(float(snapshot_param), tz=timezone.utc)
                self.snapshot_timestamp = snapshot_param
                # Filter queryset to freeze view at the snapshot time
                queryset = queryset.filter(updated_at__lte=dt)
            except (ValueError, TypeError):
                # Fallback to current time if format is invalid
                dt = timezone.now()
                self.snapshot_timestamp = str(dt.timestamp())
                queryset = queryset.filter(updated_at__lte=dt)
        else:
            # First request: freeze the view at the current timestamp
            dt = timezone.now()
            self.snapshot_timestamp = str(dt.timestamp())
            queryset = queryset.filter(updated_at__lte=dt)

        # Delegate cursor filtering to the base DRF class
        return super().paginate_queryset(queryset, request, view)

    def get_next_link(self):
        next_link = super().get_next_link()
        if next_link and hasattr(self, 'snapshot_timestamp'):
            return replace_query_param(next_link, 'snapshot_timestamp', self.snapshot_timestamp)
        return next_link

    def get_previous_link(self):
        prev_link = super().get_previous_link()
        if prev_link and hasattr(self, 'snapshot_timestamp'):
            return replace_query_param(prev_link, 'snapshot_timestamp', self.snapshot_timestamp)
        return prev_link

    def get_paginated_response(self, data):
        return Response({
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'snapshot_timestamp': float(self.snapshot_timestamp) if hasattr(self, 'snapshot_timestamp') else None,
            'results': data
        })
