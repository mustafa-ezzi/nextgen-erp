import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import authService from "../../api/services/authService";
import Button from "../ui/Button";

const linkClass = ({ isActive }) =>
  `rounded-xl px-3 py-2 text-sm font-semibold transition ${
    isActive
      ? "bg-[#0B1F3A] text-[#F4E4A8]"
      : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
  }`;

const PortalLayout = () => {
  const { logout, portalCustomerName } = useAuth();
  const navigate = useNavigate();

  const signOut = async () => {
    await authService.logout();
    logout();
    navigate("/portal/login", { replace: true });
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50/40 to-slate-100 dark:from-slate-950 dark:via-slate-900 dark:to-slate-950">
      <header className="border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#D4AF37]">
              NextGen client portal
            </p>
            <h1 className="text-lg font-extrabold text-slate-900 dark:text-slate-100">
              {portalCustomerName || "Your projects"}
            </h1>
          </div>
          <nav className="flex flex-wrap items-center gap-2">
            <NavLink to="/portal" end className={linkClass}>
              Home
            </NavLink>
            <NavLink to="/portal/projects" className={linkClass}>
              Projects
            </NavLink>
            <NavLink to="/portal/quotations" className={linkClass}>
              Quotations
            </NavLink>
            <NavLink to="/portal/documents" className={linkClass}>
              Documents
            </NavLink>
            <NavLink to="/portal/notifications" className={linkClass}>
              Notifications
            </NavLink>
            <Button type="button" variant="secondary" onClick={signOut}>
              Sign out
            </Button>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
};

export default PortalLayout;