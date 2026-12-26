import { z } from "zod";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import warehouseService from "../../api/services/warehouseService";
import projectService from "../../api/services/projectService";
import StateView from "../../components/StateView";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import ConfirmModal from "../../components/ui/ConfirmModal";
import IconButton from "../../components/ui/IconButton";
import { useToast } from "../../context/ToastContext";

const schema = z
  .object({
    name: z.string().trim().min(1, "Name is required"),
    location: z.string().trim().min(1, "Location is required"),
    store_type: z.enum(["CENTRAL", "PROJECT"]),
    project_id: z.string().optional(),
    project_name: z.string().trim().optional(),
  })
  .superRefine((values, context) => {
    if (values.store_type === "PROJECT" && !values.project_id && !values.project_name) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["project_id"],
        message: "Select a project for a project store",
      });
    }
  });

const WarehousePage = () => {
  const [records, setRecords] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [editingId, setEditingId] = useState("");
  const [deleteId, setDeleteId] = useState("");
  const [search, setSearch] = useState("");
  const toast = useToast();
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      name: "",
      location: "",
      store_type: "CENTRAL",
      project_id: "",
      project_name: "",
    },
  });
  const storeType = form.watch("store_type");

  const loadRecords = async (nextSearch = search) => {
    setLoading(true);
    setError("");
    try {
      const response = await warehouseService.list({
        page: 1,
        limit: 100,
        search: nextSearch,
      });
      setRecords(response.data || []);
    } catch (loadError) {
      setError(
        loadError?.response?.data?.message || "Failed to load warehouses",
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecords();
    projectService
      .options()
      .then((rows) => setProjects(rows || []))
      .catch(() => setProjects([]));
  }, []);

  const onSubmit = form.handleSubmit(async (values) => {
    try {
      if (editingId) {
        await warehouseService.update(editingId, {
          ...values,
          project_id: values.store_type === "PROJECT" ? values.project_id || null : null,
        });
        toast.success("Warehouse updated");
      } else {
        await warehouseService.create({
          ...values,
          project_id: values.store_type === "PROJECT" ? values.project_id || null : null,
        });
        toast.success("Warehouse created");
      }
      setEditingId("");
      form.reset({
        name: "",
        location: "",
        store_type: "CENTRAL",
        project_id: "",
        project_name: "",
      });
      await loadRecords();
    } catch (submitError) {
      setError(submitError?.response?.data?.message || "Save failed");
    }
  });

  const onDelete = async (id) => {
    try {
      await warehouseService.remove(id);
      toast.success("Warehouse deleted");
      await loadRecords();
    } catch (deleteError) {
      const message = deleteError?.response?.data?.message || "Delete failed";
      setError(message);
      toast.error(message);
    }
  };

  return (
    <section className="space-y-6">
      <ConfirmModal
        open={Boolean(deleteId)}
        title="Delete Warehouse"
        description="This action will soft delete the warehouse if no active stock records depend on it. Continue?"
        onCancel={() => setDeleteId("")}
        onConfirm={async () => {
          const selectedId = deleteId;
          setDeleteId("");
          await onDelete(selectedId);
        }}
      />

      <Card className="bg-[linear-gradient(135deg,rgba(255,255,255,0.92),rgba(240,248,255,0.96))]">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <h2 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900">
            Warehouses
          </h2>
          <div className="flex gap-2">
            <FormInput
              placeholder="Search warehouse or location"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  loadRecords(search);
                }
              }}
            />
            <Button
              type="button"
              variant="secondary"
              onClick={() => loadRecords(search)}
            >
              Search
            </Button>
          </div>
        </div>
      </Card>

      <Card>
        <form
          className="grid gap-4 md:grid-cols-2 xl:grid-cols-5"
          onSubmit={onSubmit}
        >
          <FormInput
            label="Warehouse Name"
            required
            placeholder="Warehouse name"
            error={form.formState.errors.name?.message}
            {...form.register("name")}
          />
          <FormInput
            label="Location"
            required
            placeholder="Warehouse location"
            error={form.formState.errors.location?.message}
            {...form.register("location")}
          />
          <label className="space-y-2 text-sm">
            <span className="block font-semibold text-slate-700">Store type</span>
            <select
              className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm"
              {...form.register("store_type")}
            >
              <option value="CENTRAL">Central warehouse</option>
              <option value="PROJECT">Project store</option>
            </select>
          </label>
          <label className="space-y-2 text-sm">
            <span className="block font-semibold text-slate-700">Project</span>
            <select
              className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm"
              disabled={storeType !== "PROJECT"}
              {...form.register("project_id")}
              onChange={(event) => {
                const project = projects.find((row) => row.id === event.target.value);
                form.setValue("project_id", event.target.value);
                form.setValue("project_name", project?.name || "");
              }}
            >
              <option value="">Select project</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.project_number} · {project.name}
                </option>
              ))}
            </select>
            {form.formState.errors.project_id?.message ? (
              <p className="text-xs text-rose-600">{form.formState.errors.project_id.message}</p>
            ) : null}
          </label>
          <Button className="md:mt-[34px]" type="submit">
            {editingId ? "Update" : "Create"}
          </Button>
        </form>
      </Card>

      <StateView
        loading={loading}
        error={error}
        isEmpty={!loading && !error && records.length === 0}
        emptyMessage="No warehouses found"
      >
        <Card className="overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[620px] text-sm">
              <thead className="bg-[linear-gradient(180deg,#edf4ff,#e1ebff)] text-left">
                <tr>
                  <th className="px-5 py-4 font-bold text-slate-700">Name</th>
                  <th className="px-5 py-4 font-bold text-slate-700">
                    Location
                  </th>
                  <th className="px-5 py-4 font-bold text-slate-700">Type</th>
                  <th className="px-5 py-4 font-bold text-slate-700">Project</th>
                  <th className="px-5 py-4 text-right font-bold text-slate-700">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {records.map((row) => (
                  <tr
                    key={row.id}
                    className="border-t border-slate-100 bg-white/80 transition hover:bg-blue-50/50"
                  >
                    <td className="px-5 py-4 font-semibold text-slate-800">
                      {row.name}
                    </td>
                    <td className="px-5 py-4 text-slate-600">{row.location}</td>
                    <td className="px-5 py-4 text-slate-600">
                      {row.store_type === "PROJECT"
                        ? "Project store"
                        : "Central warehouse"}
                    </td>
                    <td className="px-5 py-4 text-slate-600">
                      {row.project_name || "—"}
                    </td>
                    <td className="px-5 py-4 text-right">
                      <span className="inline-flex gap-2">
                        <IconButton
                          icon="edit"
                          label="Edit warehouse"
                          onClick={() => {
                            setEditingId(row.id);
                            form.reset({
                              name: row.name,
                              location: row.location,
                              store_type: row.store_type || "CENTRAL",
                              project_id: row.project_id || "",
                              project_name: row.project_name || "",
                            });
                          }}
                        />
                        <IconButton
                          icon="delete"
                          label="Delete warehouse"
                          onClick={() => setDeleteId(row.id)}
                        />
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </StateView>
    </section>
  );
};

export default WarehousePage;
