import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import inventoryOpsService from "../../api/services/inventoryOpsService";
import warehouseService from "../../api/services/warehouseService";
import productService from "../../api/services/productService";
import rawMaterialService from "../../api/services/rawMaterialService";
import projectService from "../../api/services/projectService";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const emptyLine = () => ({
  itemType: "FINISHED_GOOD",
  itemId: "",
  quantity: "1",
});

const MaterialIssuesPage = () => {
  const toast = useToast();
  const [records, setRecords] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [products, setProducts] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    date: new Date().toISOString().slice(0, 10),
    warehouseId: "",
    projectId: "",
    projectName: "",
    remarks: "",
    lines: [emptyLine()],
  });

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await inventoryOpsService.listIssues({ page: 1, limit: 50 });
      setRecords(response.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load material issues");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    Promise.all([
      warehouseService.options(),
      productService.options(),
      rawMaterialService.options(),
      projectService.options(),
    ])
      .then(([warehouseRows, productRows, materialRows, projectRows]) => {
        setWarehouses(warehouseRows || []);
        setProducts(productRows || []);
        setMaterials(materialRows || []);
        setProjects(projectRows || []);
      })
      .catch(() => toast.error("Failed to load stores or items"));
  }, [toast]);

  const updateLine = (index, patch) => {
    setForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) =>
        lineIndex === index ? { ...line, ...patch } : line,
      ),
    }));
  };

  const submit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      const response = await inventoryOpsService.createIssue({
        date: form.date,
        warehouse_id: form.warehouseId,
        project_id: form.projectId || null,
        project_name: form.projectName,
        remarks: form.remarks,
        lines: form.lines.map((line) => ({
          item_type: line.itemType,
          product_id: line.itemType === "FINISHED_GOOD" ? line.itemId : null,
          raw_material_id: line.itemType === "RAW_MATERIAL" ? line.itemId : null,
          quantity: line.quantity,
        })),
      });
      toast.success(response.message);
      setForm((current) => ({
        ...current,
        remarks: "",
        lines: [emptyLine()],
      }));
      await load();
    } catch (submitError) {
      toast.error(parseApiError(submitError).message || "Failed to post material issue");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Material issues
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Issue stock from a warehouse or project store to a project.
          </p>
        </div>
        <form className="space-y-4" onSubmit={submit}>
          <div className="grid gap-4 md:grid-cols-2">
            <FormInput
              label="Date"
              type="date"
              required
              value={form.date}
              onChange={(event) =>
                setForm((current) => ({ ...current, date: event.target.value }))
              }
            />
            <label className="space-y-1 text-sm">
              <span className="font-medium">Store</span>
              <select
                className={selectClassName}
                required
                value={form.warehouseId}
                onChange={(event) => {
                  const warehouse = warehouses.find(
                    (row) => row.id === event.target.value,
                  );
                  const matchedProject = projects.find(
                    (row) =>
                      row.id === warehouse?.project_id ||
                      row.name === warehouse?.project_name,
                  );
                  setForm((current) => ({
                    ...current,
                    warehouseId: event.target.value,
                    projectId: matchedProject?.id || current.projectId,
                    projectName:
                      matchedProject?.name ||
                      warehouse?.project_name ||
                      current.projectName,
                  }));
                }}
              >
                <option value="">Select store</option>
                {warehouses.map((warehouse) => (
                  <option key={warehouse.id} value={warehouse.id}>
                    {warehouse.name}
                    {warehouse.store_type === "PROJECT" ? " (Project)" : ""}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-1 text-sm">
              <span className="font-medium">Project</span>
              <select
                className={selectClassName}
                required
                value={form.projectId}
                onChange={(event) => {
                  const project = projects.find((row) => row.id === event.target.value);
                  setForm((current) => ({
                    ...current,
                    projectId: event.target.value,
                    projectName: project?.name || "",
                  }));
                }}
              >
                <option value="">Select project</option>
                {projects.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.project_number} · {project.name}
                  </option>
                ))}
              </select>
            </label>
            <FormInput
              label="Remarks"
              value={form.remarks}
              onChange={(event) =>
                setForm((current) => ({ ...current, remarks: event.target.value }))
              }
            />
          </div>
          {form.lines.map((line, index) => (
            <div
              key={index}
              className="grid gap-3 rounded-2xl border border-slate-200 p-3 md:grid-cols-4"
            >
              <select
                className={selectClassName}
                value={line.itemType}
                onChange={(event) =>
                  updateLine(index, { itemType: event.target.value, itemId: "" })
                }
              >
                <option value="FINISHED_GOOD">Finished good</option>
                <option value="RAW_MATERIAL">Raw material</option>
              </select>
              <select
                className={selectClassName}
                required
                value={line.itemId}
                onChange={(event) => updateLine(index, { itemId: event.target.value })}
              >
                <option value="">Select item</option>
                {(line.itemType === "FINISHED_GOOD" ? products : materials).map(
                  (item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ),
                )}
              </select>
              <FormInput
                label="Quantity"
                type="number"
                min="0.0001"
                step="0.0001"
                required
                value={line.quantity}
                onChange={(event) =>
                  updateLine(index, { quantity: event.target.value })
                }
              />
              <Button
                type="button"
                variant="secondary"
                className="md:mt-6"
                onClick={() =>
                  setForm((current) => ({
                    ...current,
                    lines:
                      current.lines.length === 1
                        ? current.lines
                        : current.lines.filter((_, lineIndex) => lineIndex !== index),
                  }))
                }
              >
                Remove
              </Button>
            </div>
          ))}
          <div className="flex gap-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() =>
                setForm((current) => ({
                  ...current,
                  lines: [...current.lines, emptyLine()],
                }))
              }
            >
              Add line
            </Button>
            <Button type="submit" disabled={submitting}>
              Post issue
            </Button>
          </div>
        </form>
      </Card>

      <Card>
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && records.length === 0}
          emptyMessage="No material issues yet."
        >
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                <tr>
                  <th className="px-3 py-2">Issue</th>
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Store</th>
                  <th className="px-3 py-2">Project</th>
                  <th className="px-3 py-2">Items</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id} className="border-t border-slate-100">
                    <td className="px-3 py-3 font-semibold">{record.issue_number}</td>
                    <td className="px-3 py-3">{record.date}</td>
                    <td className="px-3 py-3">{record.warehouse_name}</td>
                    <td className="px-3 py-3">{record.project_name}</td>
                    <td className="px-3 py-3">
                      {(record.lines || [])
                        .map((line) => `${line.item_name} × ${line.quantity}`)
                        .join(", ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </StateView>
      </Card>
    </div>
  );
};

export default MaterialIssuesPage;
