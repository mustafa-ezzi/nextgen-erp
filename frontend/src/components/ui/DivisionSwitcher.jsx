import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

/**
 * Top-bar division picker. Uses a portaled menu so options always open below
 * the control (native &lt;select&gt; can flip upward unpredictably in Electron).
 */
const DivisionSwitcher = ({
  value,
  options = [],
  showAllOption = false,
  onChange,
  className = "",
}) => {
  const buttonId = useId();
  const rootRef = useRef(null);
  const menuRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [menuStyle, setMenuStyle] = useState({ top: 0, left: 0, width: 0 });

  const selectedLabel =
    value === "ALL"
      ? "All divisions"
      : options.find((item) => item.code === value)?.name || value || "Division";

  const menuItems = [
    ...(showAllOption ? [{ code: "ALL", name: "All divisions" }] : []),
    ...options,
  ];

  const updatePosition = () => {
    const button = rootRef.current;
    if (!button) return;
    const rect = button.getBoundingClientRect();
    setMenuStyle({
      top: rect.bottom + 4,
      left: rect.left,
      width: Math.max(rect.width, 200),
    });
  };

  useLayoutEffect(() => {
    if (!open) return undefined;
    updatePosition();
    const onReposition = () => updatePosition();
    window.addEventListener("resize", onReposition);
    window.addEventListener("scroll", onReposition, true);
    return () => {
      window.removeEventListener("resize", onReposition);
      window.removeEventListener("scroll", onReposition, true);
    };
  }, [open, menuItems.length]);

  useEffect(() => {
    if (!open) return undefined;
    const onPointerDown = (event) => {
      const target = event.target;
      if (rootRef.current?.contains(target) || menuRef.current?.contains(target)) {
        return;
      }
      setOpen(false);
    };
    const onKeyDown = (event) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  const pick = (code) => {
    onChange(code);
    setOpen(false);
  };

  return (
  <>
    <div ref={rootRef} className={className}>
      <button
        id={buttonId}
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        className="flex h-8 w-full min-w-[180px] items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-2.5 text-left text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
        onClick={() => setOpen((prev) => !prev)}
      >
        <span className="truncate">{selectedLabel}</span>
        <svg
          viewBox="0 0 24 24"
          aria-hidden
          className={`h-3.5 w-3.5 shrink-0 text-slate-400 transition ${open ? "rotate-180" : ""}`}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>
    </div>
    {open &&
      createPortal(
        <div
          ref={menuRef}
          role="listbox"
          aria-labelledby={buttonId}
          className="fixed z-[200] overflow-hidden rounded-lg border border-slate-200 bg-white py-1 shadow-lg dark:border-slate-600 dark:bg-slate-800"
          style={{
            top: menuStyle.top,
            left: menuStyle.left,
            width: menuStyle.width,
          }}
        >
          {menuItems.map((item) => {
            const code = item.code;
            const active = code === value;
            return (
              <button
                key={code}
                type="button"
                role="option"
                aria-selected={active}
                className={`flex w-full px-3 py-2 text-left text-xs font-semibold transition ${
                  active
                    ? "bg-slate-100 text-slate-900 dark:bg-slate-700 dark:text-slate-50"
                    : "text-slate-700 hover:bg-slate-50 dark:text-slate-200 dark:hover:bg-slate-700/80"
                }`}
                onClick={() => pick(code)}
              >
                {item.name || code}
              </button>
            );
          })}
        </div>,
        document.body,
      )}
  </>
  );
};

export default DivisionSwitcher;