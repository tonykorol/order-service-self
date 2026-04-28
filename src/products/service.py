import logging
from uuid import UUID

from src.db.models import Product
from src.db.uow import SQLAlchemyUnitOfWork
from src.products.dto import CreateProductDTO, ProductDTO, ProductFiltersDTO, ProductListDTO, UpdateProductDTO
from src.products.mappers import product_to_dto

logger = logging.getLogger(__name__)


class ProductAlreadyExistError(Exception):
    pass


class ProductNotFoundError(Exception):
    pass


class ProductService:
    def __init__(self, uow: SQLAlchemyUnitOfWork):
        self.uow = uow

    async def create_product(self, dto: CreateProductDTO) -> ProductDTO:
        logger.info("Creating product: name=%s stock=%s price=%s", dto.name, dto.stock, dto.price)

        async with self.uow:
            existing_product = await self.uow.products.get_by_name(dto.name)
            if existing_product is not None:
                logger.warning("Product already exists: name=%s", dto.name)
                raise ProductAlreadyExistError

            product = Product(name=dto.name, price=dto.price, stock=dto.stock, is_active=dto.is_active)

            product = await self.uow.products.add(product)

            logger.info("Product created: product_id=%s name=%s", product.id, product.name)
            return product_to_dto(product)

    async def update_product(
        self,
        product_id: UUID,
        dto: UpdateProductDTO,
    ) -> ProductDTO:
        logger.info("Updating product: product_id=%s", product_id)

        async with self.uow:
            product = await self.uow.products.get_by_id(product_id)
            if product is None:
                logger.warning("Product not found: product_id=%s", product_id)
                raise ProductNotFoundError

            product = await self.uow.products.update(product, dto)
            logger.info("Product updated: product_id=%s", product.id)
            return product_to_dto(product)

    async def list_products(self, filters: ProductFiltersDTO) -> ProductListDTO:
        async with self.uow:
            products, next_cursor = await self.uow.products.list(filters)

            return ProductListDTO(items=[product_to_dto(product) for product in products], next_cursor=next_cursor)
