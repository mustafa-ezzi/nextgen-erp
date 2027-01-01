export const COMPANY_ROLE_OPTIONS = [
  { id: "SUPER_ADMIN", label: "Super Admin", superAdminOnly: true },
  { id: "GENERAL_MANAGER", label: "General Manager" },
  { id: "DEPARTMENT_MANAGER", label: "Department Manager" },
  { id: "EMPLOYEE", label: "Employee" },
];

export const companyRoleOptionsForUser = (isSuperAdmin) =>
  COMPANY_ROLE_OPTIONS.filter(
    (role) => !role.superAdminOnly || isSuperAdmin,
  );

export const roleNeedsModulePermissions = (role) =>
  role !== "GENERAL_MANAGER" && role !== "SUPER_ADMIN";
