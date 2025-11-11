from django.db import models
from django.db.models import Min, Max, F, Case, When, Q, DecimalField, Sum



class ProductQuerySet(models.QuerySet):
    
    def with_price_data(self):

        variant_final_price = Case(
            When(
                variants__sale_price__isnull = False,
                then=F('variants__sale_price')
            ),
            default=F('variants__price'),
            output_field=DecimalField()
        )

        # 5-2-E
        active_variants_filter = Q(variants__is_active=True)

        return self.annotate(

            # 5-2-G
            annotated_min_price = Min(variant_final_price, filter=active_variants_filter),
            annotated_max_price = Max(variant_final_price, filter=active_variants_filter),

            # 5-2-H
            annotated_min_base_price = Min('variants__price', filter=active_variants_filter),
            annotated_max_base_price = Max('variants__price', filter=active_variants_filter),
        )





    def with_stock_data(self):

        active_variants_filter = Q(variants__is_active=True)

        # 5-3-C
        stock_annotation = Case(
            When(
                # 5-3-C
                # product_type = Product.ProductType.SIMPLE,
                product_type="simple",
                then=F('stock')
            ),
            When(
                # product_type = Product.ProductType.VARIABLE,
                product_type="variable",
                then=Sum('variants__stock', filter=active_variants_filter)
            )
        )

        return self.annotate(annotated_stock=stock_annotation)
    




    # 5-3-E
    def with_cover_image(self):
        return self.prefetch_related('images')





class ProductManager(models.Manager):
    
    # 5-2-I.1
    def get_queryset(self):
        return ProductQuerySet(self.model, using=self._db)
    

    # 5-2-I.2  -->  5-3-G
    # def get_price_annotated_queryset(self):
    #     return self.get_queryset().with_price_data()
    