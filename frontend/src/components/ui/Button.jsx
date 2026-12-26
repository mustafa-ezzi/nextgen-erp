const variants = {
  primary:
    "border border-[#c4a02f] bg-gradient-to-r from-[#0B1F3A] to-[#16365f] text-[#F4E4A8] shadow-[0_18px_30px_-18px_rgba(11,31,58,0.85)] hover:from-[#123056] hover:to-[#1d4474] dark:border-[#E8C547] dark:from-[#D4AF37] dark:to-[#E8C547] dark:text-[#0B1F3A]",
  secondary:
    "border border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200 dark:hover:border-slate-500 dark:hover:bg-slate-700",
  danger:
    "border border-rose-200 bg-rose-50 text-rose-700 hover:border-rose-300 hover:bg-rose-100 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-300 dark:hover:border-rose-700 dark:hover:bg-rose-950/60",
  ghost:
    "border border-transparent bg-transparent text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800",
};

const Button = ({
  type = "button",
  variant = "primary",
  className = "",
  ...props
}) => (
  <button
    type={type}
    className={`inline-flex items-center justify-center rounded-2xl px-4 py-2.5 text-sm font-semibold transition duration-200 disabled:cursor-not-allowed disabled:opacity-60 ${variants[variant]} ${className}`}
    {...props}
  />
);

export default Button;
