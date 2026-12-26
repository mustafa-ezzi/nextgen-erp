import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import procurementService from "../../api/services/procurementService";
import warehouseService from "../../api/services/warehouseService";
import projectService from "../../api/services/projectService";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const emptyLine = () => ({
  itemType: "RAW_MATERIAL",
  itemId: "",
  quantity: "1",
});

const CreatePurchaseRequestPage = () => {
  const navigate = useNavigate();
  const toast = useToast();
  const { tenantId } = useAuth();
  const [warehouses, setWarehouses] = useState([]);
  const [projects, setProjects] = useState([]);
  const [items, setItems] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    date: new Date().toISOString().slice(0, 10),
    neededBy: "",
    warehouseId: "",
    projectId: "",
    purpose: "",
    lines: [emptyLine()],
  });

  useEffect(() => {
    warehouseService
      .options()
      .then((rows) => setWarehouses(rows || []))
      .catch(() => toast.error("Failed to load warehouses"));
    projectService
      .options()
      .then((rows) => setProjects(rows || []))
      .catch(() => toast.error("Failed to load projects"));
  }, [toast]);

  useEffect(() => {
    if (!form.warehouseId) {
      setItems([]);
      return;
    }
    procurementService
      .getProductOptions(form.warehouseId)
      .then((rows) => setItems(rows || []))
      .catch(() => toast.error("Failed to load items"));
  }, [form.warehouseId, toast]);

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
      const response = await procurementService.createRequest({
        tenant_id: tenantId,
        date: form.date,
        needed_by: form.neededBy || null,
        warehouse_id: form.warehouseId,
        project_id: form.projectId || null,
        purpose: form.purpose,
        lines: form.lines.map((line) => ({
          item_type: line.itemType,
          product_id: line.itemType === "FINISHED_GOOD" ? line.itemId : null,
          raw_material_id: line.itemType === "RAW_MATERIAL" ? line.itemId : null,
          quantity: line.quantity,
        })),
      });
      toast.success(response.message);
      navigate("/procurement/requests");
    } catch (error) {
      toast.error(parseApiError(error).message || "Failed to submit purchase request");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
          New purchase request
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          The request stays pending until Super Admin or General Manager approves it.
        </p>
      </div>
      <form className="space-y-4" onSubmit={submit}>
        <div className="grid gap-4 md:grid-cols-2">
          <FormInput
            label="Date"
            type="date"
            required
            value={form.date}
            onChange={(event) => setForm((current) => ({ ...current, date: event.target.value }))}
          />
          <FormInput
            label="Needed by"
            type="date"
            value={form.neededBy}
            onChange={(event) =>
              setForm((current) => ({ ...current, neededBy: event.target.value }))
            }
          />
          <label className="space-y-1 text-sm">
            <span className="font-medium">Warehouse</span>
            <select
              className={selectClassName}
              required
              value={form.warehouseId}
              onChange={(event) =>
                setForm((current) => ({ ...current, warehouseId: event.target.value }))
              }
            >
              <option value="">Select warehouse</option>
              {warehouses.map((warehouse) => (
                <option key={warehouse.id} value={warehouse.id}>
                  {warehouse.name}
                </option>
              ))}
            </select>
          </label>
          <label className="space-y-1 text-sm">
            <span className="font-medium">Project</span>
            <select
              className={selectClassName}
              value={form.projectId}
              onChange={(event) =>
                setForm((current) => ({ ...current, projectId: event.target.value }))
              }
            >
              <option value="">No project</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.project_number} · {project.name}
                </option>
              ))}
            </select>
          </label>
          <FormInput
            label="Purpose"
            required
            value={form.purpose}
            onChange={(event) =>
              setForm((current) => ({ ...current, purpose: event.target.value }))
            }
          />
        </div>
        <div className="space-y-3">
          {form.lines.map((line, index) => (
            <div key={index} className="grid gap-3 rounded-2xl border border-slate-200 p-3 md:grid-cols-4">
              <select
                className={selectClassName}
                value={line.itemType}
                onChange={(event) =>
                  updateLine(index, { itemType: event.target.value, itemId: "" })
                }
              >
                <option value="RAW_MATERIAL">Raw material</option>
                <option value="FINISHED_GOOD">Finished good</option>
              </select>
              <select
                className={selectClassName}
                required
                value={line.itemId}
                onChange={(event) => updateLine(index, { itemId: event.target.value })}
              >
                <option value="">Select item</option>
                {items
                  .filter((item) => item.item_type === line.itemType)
                  .map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ))}
              </select>
              <FormInput
                label="Quantity"
                type="number"
                min="0.0001"
                step="0.0001"
                required
                value={line.quantity}
                onChange={(event) => updateLine(index, { quantity: event.target.value })}
              />
              <div className="flex items-end">
                <Button
                  type="button"
                  variant="secondary"
                  disabled={form.lines.length === 1}
                  onClick={() =>
                    setForm((current) => ({
                      ...current,
                      lines: current.lines.filter((_, lineIndex) => lineIndex !== index),
                    }))
                  }
                >
                  Remove
                </Button>
              </div>
            </div>
          ))}
          <Button
            type="button"
            variant="secondary"
            onClick={() =>
              setForm((current) => ({ ...current, lines: [...current.lines, emptyLine()] }))
            }
          >
            Add item
          </Button>
        </div>
        <div className="flex gap-2">
          <Button type="submit" disabled={submitting}>
            Submit request
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate("/procurement/requests")}>
            Cancel
          </Button>
        </div>
      </form>
    </Card>
  );
};

export default CreatePurchaseRequestPage;
