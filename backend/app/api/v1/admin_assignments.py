"""Administrator endpoints for managing merchant-to-shop assignments."""

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.session import get_db
from app.models.admin import Admin
from app.models.assignment import AssignmentStatus
from app.schemas.assignment import AssignmentCreate, AssignmentDetailRead
from app.schemas.common import PaginatedResponse
from app.services import assignment_service

router = APIRouter(prefix="/admin/assignments", tags=["Admin - Assignments"])


@router.post(
    "",
    response_model=AssignmentDetailRead,
    status_code=status.HTTP_201_CREATED,
    summary="Assign a merchant to a ration shop",
    responses={
        status.HTTP_201_CREATED: {"description": "Active merchant-shop assignment created"},
        status.HTTP_400_BAD_REQUEST: {"description": "Merchant account is inactive or suspended"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Merchant or ration shop not found"},
        status.HTTP_409_CONFLICT: {"description": "Merchant already has an active assignment to this shop"},
    },
)
def create_assignment_endpoint(
    payload: AssignmentCreate,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AssignmentDetailRead:
    """Create an active assignment between an owned active merchant and an owned shop."""
    assignment = assignment_service.create_assignment(
        db=db,
        admin_id=current_admin.id,
        payload=payload,
    )
    return assignment_service.to_assignment_detail(assignment)


@router.get(
    "",
    response_model=PaginatedResponse[AssignmentDetailRead],
    status_code=status.HTTP_200_OK,
    summary="List administrator's merchant-shop assignments",
    responses={
        status.HTTP_200_OK: {"description": "Paginated list of assignments owned by the caller"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
    },
)
def list_assignments_endpoint(
    merchant_id: int | None = Query(default=None, gt=0, description="Filter by merchant ID"),
    shop_id: int | None = Query(default=None, gt=0, description="Filter by shop ID"),
    assignment_status: AssignmentStatus | None = Query(
        default=None,
        description="Filter by assignment status",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AssignmentDetailRead]:
    """List merchant-shop assignments belonging to the authenticated administrator."""
    items, total = assignment_service.list_assignments(
        db=db,
        admin_id=current_admin.id,
        merchant_id=merchant_id,
        shop_id=shop_id,
        assignment_status=assignment_status,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[AssignmentDetailRead](
        items=[assignment_service.to_assignment_detail(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{assignment_id}",
    response_model=AssignmentDetailRead,
    status_code=status.HTTP_200_OK,
    summary="Get assignment details",
    responses={
        status.HTTP_200_OK: {"description": "Assignment details"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Assignment not found"},
    },
)
def get_assignment_endpoint(
    assignment_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AssignmentDetailRead:
    """Retrieve a single assignment owned by the authenticated administrator."""
    assignment = assignment_service.get_owned_assignment(
        db=db,
        admin_id=current_admin.id,
        assignment_id=assignment_id,
    )
    return assignment_service.to_assignment_detail(assignment)


@router.patch(
    "/{assignment_id}/deactivate",
    response_model=AssignmentDetailRead,
    status_code=status.HTTP_200_OK,
    summary="Deactivate a merchant-shop assignment",
    responses={
        status.HTTP_200_OK: {"description": "Assignment deactivated"},
        status.HTTP_400_BAD_REQUEST: {"description": "Assignment is already inactive"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Assignment not found"},
    },
)
def deactivate_assignment_endpoint(
    assignment_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AssignmentDetailRead:
    """Deactivate an existing active merchant-shop assignment."""
    assignment = assignment_service.deactivate_assignment(
        db=db,
        admin_id=current_admin.id,
        assignment_id=assignment_id,
    )
    return assignment_service.to_assignment_detail(assignment)
