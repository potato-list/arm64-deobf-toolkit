from fastapi import APIRouter
from . import views

router = APIRouter(prefix='')

router.add_api_route('d_', views.add_account, methods=[''])
router.add_api_route('xut', views.expire_account, methods=[''])
router.add_api_route('', views.account_list, methods=[''])
router.add_api_route('', views.search, methods=[''])