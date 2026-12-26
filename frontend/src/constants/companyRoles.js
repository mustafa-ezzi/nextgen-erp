export const COMPANY_ROLE_OPTIONS = [
  { id: "GENERAL_MANAGER", label: "General Manager" },
  { id: "DEPARTMENT_MANAGER", label: "Department Manager" },
  { id: "EMPLOYEE", label: "Employee" },
];

export const roleNeedsModulePermissions = (role) =>
  role !== "GENERAL_MANAGER" && role !== "SUPER_ADMIN";
