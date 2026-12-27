import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, useNavigate } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import portalService from "../../api/services/portalService";

const emailSchema = z.object({
  email: z.string().email(),
  password: z.string().min(6),
});

const otpRequestSchema = z.object({
  phoneNumber: z.string().min(8, "Enter your mobile number"),
});

const otpVerifySchema = z.object({
  phoneNumber: z.string().min(8),
  code: z.string().min(4, "Enter the code"),
});

const applyPortalLogin = (response, login, navigate, toast) => {
  const accessToken = response?.access;
  const refreshToken = response?.refresh;
  const user = response?.user;
  if (!accessToken || !user) {
    throw new Error("Invalid login response");
  }
  localStorage.setItem("token", accessToken);
  localStorage.setItem("refreshToken", refreshToken || "");
  localStorage.setItem("tenantId", user.tenant_id || "");
  login({
    token: accessToken,
    tenantId: user.tenant_id || "",
    allowedDimensions: user.allowed_dimensions || [],
    isTenantChild: false,
    uiPermissions: [],
    companyRole: user.company_role || "CLIENT",
    isPortalClient: true,
    portalCustomerId: user.portal_customer_id || "",
    portalCustomerName: user.portal_customer_name || user.business_name || "",
  });
  toast.success("Welcome back");
  navigate("/portal", { replace: true });
};

const PortalLoginPage = () => {
  const [mode, setMode] = useState("email");
  const [otpSent, setOtpSent] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();

  const emailForm = useForm({
    resolver: zodResolver(emailSchema),
    defaultValues: { email: "", password: "" },
  });
  const otpForm = useForm({
    resolver: zodResolver(otpVerifySchema),
    defaultValues: { phoneNumber: "", code: "" },
  });

  const onEmailLogin = emailForm.handleSubmit(async (values) => {
    try {
      const response = await portalService.login(values);
      applyPortalLogin(response, login, navigate, toast);
    } catch (error) {
      toast.error(
        error?.response?.data?.message ||
          error?.response?.data?.detail ||
          "Login failed",
      );
    }
  });

  const onOtpRequest = async () => {
    const phoneNumber = otpForm.getValues("phoneNumber");
    if (!phoneNumber || phoneNumber.length < 8) {
      toast.error("Enter your registered mobile number");
      return;
    }
    try {
      await portalService.requestOtp(phoneNumber);
      setOtpSent(true);
      toast.success("If registered, a code was sent to your phone");
    } catch (error) {
      toast.error(error?.response?.data?.message || "Could not send code");
    }
  };

  const onOtpVerify = otpForm.handleSubmit(async (values) => {
    try {
      const response = await portalService.verifyOtp(values.phoneNumber, values.code);
      applyPortalLogin(response, login, navigate, toast);
    } catch (error) {
      toast.error(error?.response?.data?.detail || "Invalid code");
    }
  });

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-[#0B1F3A] via-[#123a66] to-[#0B1F3A] px-4 py-10">
      <Card className="w-full max-w-md space-y-5">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#D4AF37]">
            NextGen ERP
          </p>
          <h1 className="text-2xl font-extrabold text-slate-900">Client portal</h1>
          <p className="mt-1 text-sm text-slate-500">
            View your projects, progress, quotations, and shared documents.
          </p>
        </div>
        <div className="flex gap-2 rounded-2xl bg-slate-100 p-1">
          <button
            type="button"
            className={`flex-1 rounded-xl py-2 text-sm font-semibold ${
              mode === "email" ? "bg-white shadow text-slate-900" : "text-slate-500"
            }`}
            onClick={() => setMode("email")}
          >
            Email
          </button>
          <button
            type="button"
            className={`flex-1 rounded-xl py-2 text-sm font-semibold ${
              mode === "otp" ? "bg-white shadow text-slate-900" : "text-slate-500"
            }`}
            onClick={() => setMode("otp")}
          >
            Mobile OTP
          </button>
        </div>
        {mode === "email" ? (
          <form className="space-y-3" onSubmit={onEmailLogin}>
            <FormInput label="Email" {...emailForm.register("email")} />
            <FormInput
              label="Password"
              type="password"
              {...emailForm.register("password")}
            />
            <Button type="submit" className="w-full">
              Sign in
            </Button>
          </form>
        ) : (
          <form className="space-y-3" onSubmit={onOtpVerify}>
            <FormInput
              label="Mobile number"
              placeholder="03XXXXXXXXX"
              {...otpForm.register("phoneNumber")}
            />
            {otpSent ? (
              <FormInput label="Login code" {...otpForm.register("code")} />
            ) : null}
            <div className="flex gap-2">
              <Button type="button" variant="secondary" className="flex-1" onClick={onOtpRequest}>
                Send code
              </Button>
              {otpSent ? (
                <Button type="submit" className="flex-1">
                  Verify
                </Button>
              ) : null}
            </div>
          </form>
        )}
        <p className="text-center text-xs text-slate-500">
          Staff user?{" "}
          <Link to="/login" className="font-semibold text-blue-700 hover:underline">
            ERP login
          </Link>
        </p>
      </Card>
    </div>
  );
};

export default PortalLoginPage;