import { useState } from "react";

const EyeIcon = ({ open }) => (
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.8"
    strokeLinecap="round"
    strokeLinejoin="round"
    className="h-4 w-4"
    aria-hidden
  >
    {open ? (
      <>
        <path d="M3 3l18 18" />
        <path d="M10.58 10.58a2 2 0 0 0 2.83 2.83" />
        <path d="M9.88 5.09A10.94 10.94 0 0 1 12 5c4.8 0 8.67 3.23 10 8-1.08 3.28-3.63 5.76-6.57 6.9" />
        <path d="M6.12 6.12C3.58 8.07 1.83 10.6 1 13c1.33 4.77 5.2 8 10 8 1.65 0 3.22-.35 4.63-.98" />
      </>
    ) : (
      <>
        <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z" />
        <circle cx="12" cy="12" r="3" />
      </>
    )}
  </svg>
);

const FormInput = ({
  label,
  required = false,
  error,
  as = "input",
  className = "",
  type,
  ...props
}) => {
  const Component = as;
  const [showPassword, setShowPassword] = useState(false);
  const isPasswordField = as === "input" && type === "password";
  const resolvedType = isPasswordField && showPassword ? "text" : type;

  return (
    <div className="space-y-2">
      {label && (
        <label className="block text-sm font-semibold text-slate-700 dark:text-slate-200">
          {label} {required && <span className="text-rose-500">*</span>}
        </label>
      )}
      {isPasswordField ? (
        <div className="relative">
          <input
            className={`theme-input pr-11 ${className}`}
            type={resolvedType}
            {...props}
          />
          <button
            type="button"
            tabIndex={-1}
            aria-label={showPassword ? "Hide password" : "Show password"}
            className="absolute right-2 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 transition hover:bg-slate-100 hover:text-slate-700 dark:text-slate-400 dark:hover:bg-slate-700 dark:hover:text-slate-200"
            onClick={() => setShowPassword((value) => !value)}
          >
            <EyeIcon open={showPassword} />
          </button>
        </div>
      ) : (
        <Component
          className={`theme-input ${className}`}
          type={resolvedType}
          {...props}
        />
      )}
      {error && (
        <p className="text-xs font-medium text-rose-600 dark:text-rose-400">
          {error}
        </p>
      )}
    </div>
  );
};

export default FormInput;
