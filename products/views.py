from rest_framework.generics import ListAPIView
from .models import Product
from .serializers import ProductSerializer
from .pagination import ProductCursorPagination

class ProductListView(ListAPIView):
    serializer_class = ProductSerializer
    pagination_class = ProductCursorPagination

    def get_queryset(self):
        queryset = Product.objects.all()
        
        # Filter by category if provided in query parameters
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
            
        return queryset
