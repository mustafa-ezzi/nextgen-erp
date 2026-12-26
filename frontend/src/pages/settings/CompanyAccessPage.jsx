import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import axiosInstance from "../../api/axiosInstance";

const CompanyAccessPage = () => {
  const toast = useToast();
  const { isSuperAdmin } = useAuth();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [target, setTarget] = useState(null);
  const [reason, setReason] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await axiosInstance.get("/auth/company-users/");
      setRows(Array.isArray(response.data) ? response.data : []);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load company users");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const assign = async () => {
    if (!target) return;
    if (!confirmed) {
      toast.error("Confirm the Super Admin assignment first.");
      return;
    }
    if (!reason.trim()) {
      toast.error("Enter a reason before assigning Super Admin.");
      return;
    }
    setSaving(true);
    try {
      await axiosInstance.post(`/auth/company-users/${target.id}/assign-super-admin/`, {
        confirm: true,
        reason: reason.trim(),
      });
      toast.success(`Super Admin assigned to ${target.email || target.username}`);
      setTarget(null);
      setReason("");
      setConfirmed(false);
      await load();
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Could not assign Super Admin");
    } finally {
      setSaving(false);
    }
  };

  if (!isSuperAdmin) {
    return (
      <Card>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Only a Super Admin can open company access.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <Card>
        <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
          Company access
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Super Admin assignment needs confirmation and a reason. The action is
          written to the activity log.
        </p>
      </Card>

      {target ? (
        <Card className="space-y-4">
          <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
            Assign Super Admin
          </h3>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            {target.email || target.username} will get Super Admin authority for
            NextGen and AL ABBAS.
          </p>
          <FormInput
            label="Reason"
            required
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
          <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200">
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            I confirm this Super Admin assignment.
          </label>
          <div className="flex gap-2">
            <Button type="button" onClick={assign} disabled={saving}>
              {saving ? "Saving..." : "Assign Super Admin"}
            </Button>
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setTarget(null);
                setReason("");
                setConfirmed(false);
              }}
            >
              Cancel
            </Button>
          </div>
        </Card>
      ) : null}

      <Card>
        {loading ? (
          <p className="text-sm text-slate-500">Loading users...</p>
        ) : error ? (
          <p className="text-sm text-rose-600">{error}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500 dark:border-slate-700">
                  <th className="px-3 py-2">User</th>
                  <th className="px-3 py-2">Role</th>
                  <th className="px-3 py-2">Divisions</th>
                  <th className="px-3 py-2">Action</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr
                    key={row.id}
                    className="border-b border-slate-100 dark:border-slate-800"
                  >
                    <td className="px-3 py-3">
                      <div className="font-semibold text-slate-800 dark:text-slate-100">
                        {row.username}
                      </div>
                      <div className="text-xs text-slate-500">{row.email}</div>
                    </td>
                    <td className="px-3 py-3">{row.role_label || row.company_role}</td>
                    <td className="px-3 py-3">
                      {(row.allowed_dimensions || [])
                        .map((item) => item.name || item.code)
                        .join(", ") || "—"}
                    </td>
                    <td className="px-3 py-3">
                      {row.is_super_admin ? (
                        <span className="text-xs font-semibold text-[#B8942A]">
                          Super Admin
                        </span>
                      ) : (
                        <Button
                          type="button"
                          variant="secondary"
                          onClick={() => {
                            setTarget(row);
                            setReason("");
                            setConfirmed(false);
                          }}
                        >
                          Assign Super Admin
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};

export default CompanyAccessPage;
