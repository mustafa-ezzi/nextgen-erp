from rest_framework.routers import DefaultRouter

from hr.views import (
    AttendanceRecordViewSet,
    EmployeeProfileViewSet,
    LeaveRequestViewSet,
    PayrollRunViewSet,
)

router = DefaultRouter()
router.register("employees", EmployeeProfileViewSet, basename="hr-employees")
router.register("attendance", AttendanceRecordViewSet, basename="hr-attendance")
router.register("leave-requests", LeaveRequestViewSet, basename="hr-leave")
router.register("payrolls", PayrollRunViewSet, basename="hr-payrolls")

urlpatterns = router.urls