import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import projectService from "../../api/services/projectService";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const ProjectDetailPage = () => {
  const { id } = useParams();
  const toast = useToast();
  const [project, setProject] = useState(null);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [expense, setExpense] = useState({
    date: new Date().toISOString().slice(0, 10),
    category: "SITE",
    description: "",
    amount: "",
  });
  const [update, setUpdate] = useState({
    date: new Date().toISOString().slice(0, 10),
    workDone: "",
    progressPercent: "",
    remarks: "",
  });
  const [photo, setPhoto] = useState({ file: null, caption: "" });
  const [team, setTeam] = useState({ userId: "", roleLabel: "Site team" });
  const [stageName, setStageName] = useState("");
  const [budgetLine, setBudgetLine] = useState({
    category: "MATERIAL",
    description: "",
    amount: "",
  });

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await projectService.getById(id);
      setProject(data);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load project");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    projectService
      .lookups("users")
      .then((rows) => setUsers(rows || []))
      .catch(() => toast.error("Failed to load team users"));
  }, [id, toast]);

  const costing = project?.costing || {};

  return (
    <div className="space-y-6">
      <StateView loading={loading} error={error} isEmpty={!loading && !project} emptyMessage="Project not found.">
        {project ? (
          <>
            <Card className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                  {project.project_number}
                </p>
                <h2 className="mt-1 text-2xl font-bold text-slate-900 dark:text-slate-100">
                  {project.name}
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  {project.customer_name || "No client"} · {project.site_location || "No site"} ·{" "}
                  {project.status} · {project.progress_percent}%
                </p>
              </div>
              <Link to={`/projects/${project.id}/edit`}>
                <Button variant="secondary">Edit project</Button>
              </Link>
            </Card>

            <div className="grid gap-4 md:grid-cols-4">
              {[
                ["Budget", costing.budget_amount],
                ["Actual cost", costing.actual_cost],
                ["Billed", costing.billed_amount],
                ["Profit", costing.profit],
              ].map(([label, value]) => (
                <Card key={label}>
                  <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                    {label}
                  </p>
                  <p className="mt-2 text-xl font-bold text-slate-900 dark:text-slate-100">
                    {value}
                  </p>
                </Card>
              ))}
            </div>
            <Card>
              <p className="text-sm text-slate-600">
                Material {costing.material_cost} · Expenses {costing.expense_cost} · Budget
                variance {costing.budget_variance}
              </p>
            </Card>

            <Card className="space-y-3">
              <h3 className="text-lg font-bold">Team</h3>
              <div className="space-y-2 text-sm">
                {(project.team_members || []).map((member) => (
                  <p key={member.id}>
                    {member.user_email} · {member.role_label || "Team"}
                  </p>
                ))}
              </div>
              <form
                className="grid gap-3 md:grid-cols-3"
                onSubmit={async (event) => {
                  event.preventDefault();
                  try {
                    const response = await projectService.addTeamMember(project.id, {
                      user_id: Number(team.userId),
                      role_label: team.roleLabel,
                    });
                    toast.success(response.message);
                    await load();
                  } catch (submitError) {
                    toast.error(parseApiError(submitError).message || "Failed to add team member");
                  }
                }}
              >
                <select
                  className={selectClassName}
                  required
                  value={team.userId}
                  onChange={(event) =>
                    setTeam((current) => ({ ...current, userId: event.target.value }))
                  }
                >
                  <option value="">Select user</option>
                  {users.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.email}
                    </option>
                  ))}
                </select>
                <FormInput
                  value={team.roleLabel}
                  onChange={(event) =>
                    setTeam((current) => ({ ...current, roleLabel: event.target.value }))
                  }
                />
                <Button type="submit">Add member</Button>
              </form>
            </Card>

            <Card className="space-y-3">
              <h3 className="text-lg font-bold">Stages</h3>
              {(project.stages || []).map((stage) => (
                <p key={stage.id} className="text-sm">
                  {stage.name} · {stage.status} · {stage.progress_percent}%
                </p>
              ))}
              <form
                className="flex flex-col gap-3 md:flex-row"
                onSubmit={async (event) => {
                  event.preventDefault();
                  try {
                    const response = await projectService.addStage(project.id, {
                      name: stageName,
                    });
                    toast.success(response.message);
                    setStageName("");
                    await load();
                  } catch (submitError) {
                    toast.error(parseApiError(submitError).message || "Failed to add stage");
                  }
                }}
              >
                <FormInput
                  required
                  placeholder="Stage name"
                  value={stageName}
                  onChange={(event) => setStageName(event.target.value)}
                />
                <Button type="submit">Add stage</Button>
              </form>
            </Card>

            <Card className="space-y-3">
              <h3 className="text-lg font-bold">Budget lines</h3>
              {(project.budget_lines || []).map((line) => (
                <p key={line.id} className="text-sm">
                  {line.category} · {line.description} · {line.amount}
                </p>
              ))}
              <form
                className="grid gap-3 md:grid-cols-4"
                onSubmit={async (event) => {
                  event.preventDefault();
                  try {
                    const response = await projectService.addBudgetLine(project.id, {
                      category: budgetLine.category,
                      description: budgetLine.description,
                      amount: budgetLine.amount,
                    });
                    toast.success(response.message);
                    setBudgetLine({ category: "MATERIAL", description: "", amount: "" });
                    await load();
                  } catch (submitError) {
                    toast.error(parseApiError(submitError).message || "Failed to save budget line");
                  }
                }}
              >
                <select
                  className={selectClassName}
                  value={budgetLine.category}
                  onChange={(event) =>
                    setBudgetLine((current) => ({ ...current, category: event.target.value }))
                  }
                >
                  <option value="MATERIAL">Material</option>
                  <option value="LABOUR">Labour</option>
                  <option value="EXPENSE">Expense</option>
                  <option value="OTHER">Other</option>
                </select>
                <FormInput
                  required
                  placeholder="Description"
                  value={budgetLine.description}
                  onChange={(event) =>
                    setBudgetLine((current) => ({
                      ...current,
                      description: event.target.value,
                    }))
                  }
                />
                <FormInput
                  required
                  type="number"
                  step="0.0001"
                  placeholder="Amount"
                  value={budgetLine.amount}
                  onChange={(event) =>
                    setBudgetLine((current) => ({ ...current, amount: event.target.value }))
                  }
                />
                <Button type="submit">Add budget line</Button>
              </form>
            </Card>

            <Card className="space-y-3">
              <h3 className="text-lg font-bold">Project expenses</h3>
              {(project.expenses || []).map((row) => (
                <p key={row.id} className="text-sm">
                  {row.date} · {row.description} · {row.amount}
                </p>
              ))}
              <form
                className="grid gap-3 md:grid-cols-4"
                onSubmit={async (event) => {
                  event.preventDefault();
                  try {
                    const response = await projectService.addExpense(project.id, {
                      date: expense.date,
                      category: expense.category,
                      description: expense.description,
                      amount: expense.amount,
                    });
                    toast.success(response.message);
                    setExpense((current) => ({ ...current, description: "", amount: "" }));
                    await load();
                  } catch (submitError) {
                    toast.error(parseApiError(submitError).message || "Failed to save expense");
                  }
                }}
              >
                <FormInput
                  type="date"
                  required
                  value={expense.date}
                  onChange={(event) =>
                    setExpense((current) => ({ ...current, date: event.target.value }))
                  }
                />
                <FormInput
                  required
                  placeholder="Description"
                  value={expense.description}
                  onChange={(event) =>
                    setExpense((current) => ({ ...current, description: event.target.value }))
                  }
                />
                <FormInput
                  required
                  type="number"
                  step="0.0001"
                  placeholder="Amount"
                  value={expense.amount}
                  onChange={(event) =>
                    setExpense((current) => ({ ...current, amount: event.target.value }))
                  }
                />
                <Button type="submit">Add expense</Button>
              </form>
            </Card>

            <Card className="space-y-3">
              <h3 className="text-lg font-bold">Daily updates</h3>
              {(project.daily_updates || []).map((row) => (
                <p key={row.id} className="text-sm">
                  {row.date} · {row.work_done}
                </p>
              ))}
              <form
                className="grid gap-3 md:grid-cols-2"
                onSubmit={async (event) => {
                  event.preventDefault();
                  try {
                    const response = await projectService.addUpdate(project.id, {
                      date: update.date,
                      work_done: update.workDone,
                      progress_percent: update.progressPercent || null,
                      remarks: update.remarks,
                    });
                    toast.success(response.message);
                    setUpdate((current) => ({
                      ...current,
                      workDone: "",
                      progressPercent: "",
                      remarks: "",
                    }));
                    await load();
                  } catch (submitError) {
                    toast.error(parseApiError(submitError).message || "Failed to save update");
                  }
                }}
              >
                <FormInput
                  type="date"
                  required
                  value={update.date}
                  onChange={(event) =>
                    setUpdate((current) => ({ ...current, date: event.target.value }))
                  }
                />
                <FormInput
                  type="number"
                  min="0"
                  max="100"
                  placeholder="Progress %"
                  value={update.progressPercent}
                  onChange={(event) =>
                    setUpdate((current) => ({
                      ...current,
                      progressPercent: event.target.value,
                    }))
                  }
                />
                <FormInput
                  required
                  as="textarea"
                  rows={3}
                  placeholder="Work completed today"
                  value={update.workDone}
                  onChange={(event) =>
                    setUpdate((current) => ({ ...current, workDone: event.target.value }))
                  }
                />
                <Button type="submit">Save daily update</Button>
              </form>
            </Card>

            <Card className="space-y-3">
              <h3 className="text-lg font-bold">Site photos</h3>
              <div className="grid gap-4 md:grid-cols-3">
                {(project.photos || []).map((row) => (
                  <a key={row.id} href={row.image_url} target="_blank" rel="noreferrer">
                    <img
                      src={row.image_url}
                      alt={row.caption || "Project photo"}
                      className="h-40 w-full rounded-xl object-cover"
                    />
                    <p className="mt-2 text-sm">{row.caption || "Site photo"}</p>
                  </a>
                ))}
              </div>
              <form
                className="grid gap-3 md:grid-cols-3"
                onSubmit={async (event) => {
                  event.preventDefault();
                  if (!photo.file) {
                    toast.error("Choose a photo first");
                    return;
                  }
                  const payload = new FormData();
                  payload.append("file", photo.file);
                  payload.append("caption", photo.caption);
                  try {
                    const response = await projectService.addPhoto(project.id, payload);
                    toast.success(response.message);
                    setPhoto({ file: null, caption: "" });
                    await load();
                  } catch (submitError) {
                    toast.error(parseApiError(submitError).message || "Failed to upload photo");
                  }
                }}
              >
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={(event) =>
                    setPhoto((current) => ({
                      ...current,
                      file: event.target.files?.[0] || null,
                    }))
                  }
                />
                <FormInput
                  placeholder="Caption"
                  value={photo.caption}
                  onChange={(event) =>
                    setPhoto((current) => ({ ...current, caption: event.target.value }))
                  }
                />
                <Button type="submit">Upload photo</Button>
              </form>
            </Card>
          </>
        ) : null}
      </StateView>
    </div>
  );
};

export default ProjectDetailPage;
