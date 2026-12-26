import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import projectService from "../../api/services/projectService";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const ProjectFormPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [customers, setCustomers] = useState([]);
  const [users, setUsers] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    name: "",
    customerId: "",
    siteLocation: "",
    description: "",
    managerId: "",
    startDate: "",
    endDate: "",
    status: "ACTIVE",
    progressPercent: "0",
    budgetAmount: "0",
    estimatedCost: "0",
    contractValue: "0",
    teamUserId: "",
    teamRole: "Site team",
    stageName: "",
    budgetCategory: "MATERIAL",
    budgetDescription: "",
    budgetLineAmount: "",
  });

  useEffect(() => {
    Promise.all([projectService.lookups("customers"), projectService.lookups("users")])
      .then(([customerRows, userRows]) => {
        setCustomers(customerRows || []);
        setUsers(userRows || []);
      })
      .catch(() => toast.error("Failed to load customers or team users"));
  }, [toast]);

  useEffect(() => {
    if (!id) return;
    projectService
      .getById(id)
      .then((project) => {
        setForm((current) => ({
          ...current,
          name: project.name || "",
          customerId: project.customer_id || "",
          siteLocation: project.site_location || "",
          description: project.description || "",
          managerId: project.project_manager_id || "",
          startDate: project.start_date || "",
          endDate: project.end_date || "",
          status: project.status || "ACTIVE",
          progressPercent: String(project.progress_percent ?? 0),
          budgetAmount: String(project.budget_amount ?? 0),
          estimatedCost: String(project.estimated_cost ?? 0),
          contractValue: String(project.contract_value ?? 0),
        }));
      })
      .catch((error) => toast.error(parseApiError(error).message || "Failed to load project"));
  }, [id, toast]);

  const submit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    const payload = {
      name: form.name,
      customer_id: form.customerId || null,
      site_location: form.siteLocation,
      description: form.description,
      project_manager_id: form.managerId ? Number(form.managerId) : null,
      start_date: form.startDate || null,
      end_date: form.endDate || null,
      status: form.status,
      progress_percent: form.progressPercent,
      budget_amount: form.budgetAmount,
      estimated_cost: form.estimatedCost,
      contract_value: form.contractValue,
    };
    if (!id) {
      if (form.teamUserId) {
        payload.team_members = [
          { user_id: Number(form.teamUserId), role_label: form.teamRole },
        ];
      }
      if (form.stageName.trim()) {
        payload.stages = [{ name: form.stageName.trim(), status: "PENDING" }];
      }
      if (form.budgetDescription.trim() && form.budgetLineAmount) {
        payload.budget_lines = [
          {
            category: form.budgetCategory,
            description: form.budgetDescription.trim(),
            amount: form.budgetLineAmount,
          },
        ];
      }
    }
    try {
      const response = id
        ? await projectService.update(id, payload)
        : await projectService.create(payload);
      toast.success(response.message);
      navigate(`/projects/${response.data.id}`);
    } catch (error) {
      toast.error(parseApiError(error).message || "Failed to save project");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
          {id ? "Edit project" : "New project"}
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          Set the client, budget, manager, and opening site plan.
        </p>
      </div>
      <form className="space-y-4" onSubmit={submit}>
        <div className="grid gap-4 md:grid-cols-2">
          <FormInput
            label="Project name"
            required
            value={form.name}
            onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
          />
          <label className="space-y-1 text-sm">
            <span className="font-medium">Client</span>
            <select
              className={selectClassName}
              value={form.customerId}
              onChange={(event) =>
                setForm((current) => ({ ...current, customerId: event.target.value }))
              }
            >
              <option value="">Select client</option>
              {customers.map((customer) => (
                <option key={customer.id} value={customer.id}>
                  {customer.name}
                </option>
              ))}
            </select>
          </label>
          <FormInput
            label="Site location"
            value={form.siteLocation}
            onChange={(event) =>
              setForm((current) => ({ ...current, siteLocation: event.target.value }))
            }
          />
          <label className="space-y-1 text-sm">
            <span className="font-medium">Project manager</span>
            <select
              className={selectClassName}
              value={form.managerId}
              onChange={(event) =>
                setForm((current) => ({ ...current, managerId: event.target.value }))
              }
            >
              <option value="">Select manager</option>
              {users.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.email}
                </option>
              ))}
            </select>
          </label>
          <FormInput
            label="Start date"
            type="date"
            value={form.startDate}
            onChange={(event) =>
              setForm((current) => ({ ...current, startDate: event.target.value }))
            }
          />
          <FormInput
            label="End date"
            type="date"
            value={form.endDate}
            onChange={(event) =>
              setForm((current) => ({ ...current, endDate: event.target.value }))
            }
          />
          <label className="space-y-1 text-sm">
            <span className="font-medium">Status</span>
            <select
              className={selectClassName}
              value={form.status}
              onChange={(event) =>
                setForm((current) => ({ ...current, status: event.target.value }))
              }
            >
              <option value="DRAFT">Draft</option>
              <option value="ACTIVE">Active</option>
              <option value="ON_HOLD">On hold</option>
              <option value="COMPLETED">Completed</option>
              <option value="CANCELLED">Cancelled</option>
            </select>
          </label>
          <FormInput
            label="Progress %"
            type="number"
            min="0"
            max="100"
            value={form.progressPercent}
            onChange={(event) =>
              setForm((current) => ({ ...current, progressPercent: event.target.value }))
            }
          />
          <FormInput
            label="Budget"
            type="number"
            step="0.0001"
            value={form.budgetAmount}
            onChange={(event) =>
              setForm((current) => ({ ...current, budgetAmount: event.target.value }))
            }
          />
          <FormInput
            label="Estimated cost"
            type="number"
            step="0.0001"
            value={form.estimatedCost}
            onChange={(event) =>
              setForm((current) => ({ ...current, estimatedCost: event.target.value }))
            }
          />
          <FormInput
            label="Contract value"
            type="number"
            step="0.0001"
            value={form.contractValue}
            onChange={(event) =>
              setForm((current) => ({ ...current, contractValue: event.target.value }))
            }
          />
        </div>
        <FormInput
          label="Description"
          as="textarea"
          rows={3}
          value={form.description}
          onChange={(event) =>
            setForm((current) => ({ ...current, description: event.target.value }))
          }
        />
        {!id ? (
          <div className="grid gap-4 md:grid-cols-3">
            <label className="space-y-1 text-sm">
              <span className="font-medium">Team member</span>
              <select
                className={selectClassName}
                value={form.teamUserId}
                onChange={(event) =>
                  setForm((current) => ({ ...current, teamUserId: event.target.value }))
                }
              >
                <option value="">Optional</option>
                {users.map((user) => (
                  <option key={user.id} value={user.id}>
                    {user.email}
                  </option>
                ))}
              </select>
            </label>
            <FormInput
              label="First stage"
              value={form.stageName}
              onChange={(event) =>
                setForm((current) => ({ ...current, stageName: event.target.value }))
              }
            />
            <FormInput
              label="Budget line"
              placeholder="Material / labour"
              value={form.budgetDescription}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  budgetDescription: event.target.value,
                }))
              }
            />
            <FormInput
              label="Budget line amount"
              type="number"
              step="0.0001"
              value={form.budgetLineAmount}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  budgetLineAmount: event.target.value,
                }))
              }
            />
          </div>
        ) : null}
        <div className="flex gap-3">
          <Button type="submit" disabled={submitting}>
            {submitting ? "Saving..." : "Save project"}
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate("/projects")}>
            Cancel
          </Button>
        </div>
      </form>
    </Card>
  );
};

export default ProjectFormPage;
