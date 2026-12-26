from django.conf import settings
from django.db import models

from common.models import BaseModel


class Project(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ACTIVE = "ACTIVE", "Active"
        ON_HOLD = "ON_HOLD", "On hold"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    project_number = models.CharField(max_length=50)
    name = models.CharField(max_length=255)
    customer = models.ForeignKey(
        "inventory.Customer",
        on_delete=models.PROTECT,
        related_name="projects",
        null=True,
        blank=True,
    )
    site_location = models.CharField(max_length=255, blank=True, default="")
    description = models.TextField(blank=True, default="")
    project_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="managed_projects",
        null=True,
        blank=True,
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    progress_percent = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    budget_amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    estimated_cost = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    contract_value = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_projects",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "project_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_project_number_per_tenant",
            ),
            models.UniqueConstraint(
                fields=["tenant_id", "name"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_project_name_per_tenant",
            ),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.project_number} {self.name}"


class ProjectTeamMember(BaseModel):
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="team_members"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="project_memberships",
    )
    role_label = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["project", "user"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_project_team_member",
            )
        ]
        ordering = ["created_at"]


class ProjectBudgetLine(BaseModel):
    class Category(models.TextChoices):
        MATERIAL = "MATERIAL", "Material"
        LABOUR = "LABOUR", "Labour"
        EXPENSE = "EXPENSE", "Expense"
        OTHER = "OTHER", "Other"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="budget_lines"
    )
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.OTHER
    )
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        ordering = ["created_at"]


class ProjectStage(BaseModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        COMPLETED = "COMPLETED", "Completed"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="stages")
    name = models.CharField(max_length=255)
    sort_order = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    progress_percent = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    planned_start = models.DateField(null=True, blank=True)
    planned_end = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["sort_order", "created_at"]


class ProjectExpense(BaseModel):
    class Category(models.TextChoices):
        MATERIAL = "MATERIAL", "Material"
        LABOUR = "LABOUR", "Labour"
        SITE = "SITE", "Site"
        OTHER = "OTHER", "Other"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="expenses"
    )
    date = models.DateField()
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.OTHER
    )
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="project_expenses",
    )

    class Meta:
        ordering = ["-date", "-created_at"]


class ProjectDailyUpdate(BaseModel):
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="daily_updates"
    )
    date = models.DateField()
    work_done = models.TextField()
    progress_percent = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True
    )
    remarks = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="project_daily_updates",
    )

    class Meta:
        ordering = ["-date", "-created_at"]


class ProjectPhoto(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="photos")
    daily_update = models.ForeignKey(
        ProjectDailyUpdate,
        on_delete=models.SET_NULL,
        related_name="photos",
        null=True,
        blank=True,
    )
    image_url = models.URLField(max_length=1000)
    caption = models.CharField(max_length=255, blank=True, default="")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="project_photos",
    )

    class Meta:
        ordering = ["-created_at"]
