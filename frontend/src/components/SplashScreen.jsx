import { BRAND_LOGO_BANNER } from "../constants/branding";

const SplashScreen = ({ fading = false }) => (
  <div
    className={`fixed inset-0 z-[9999] flex flex-col items-center justify-center overflow-hidden bg-[#0b1420] transition-opacity duration-700 ${
      fading ? "pointer-events-none opacity-0" : "opacity-100"
    }`}
    aria-hidden={fading}
    role="presentation"
  >
    <div className="absolute inset-0 bg-[radial-gradient(circle_at_30%_20%,rgba(251,191,36,0.18),transparent_42%),radial-gradient(circle_at_70%_80%,rgba(11,31,58,0.9),transparent_55%)]" />
    <div className="relative z-10 flex w-full max-w-lg flex-col items-center px-6 text-center">
      <img
        src={BRAND_LOGO_BANNER}
        alt="NextGen Engineering Works"
        className="w-full max-w-md object-contain drop-shadow-[0_8px_32px_rgba(0,0,0,0.45)]"
      />
      <div className="mt-10 h-1 w-28 overflow-hidden rounded-full bg-white/10">
        <div className="h-full w-1/2 animate-[splash-load_1.4s_ease-in-out_infinite] rounded-full bg-[#f4c430]" />
      </div>
      <p className="mt-6 text-[11px] font-semibold uppercase tracking-[0.35em] text-[#f4c430]/90">
        NextGen ERP
      </p>
    </div>
  </div>
);

export default SplashScreen;