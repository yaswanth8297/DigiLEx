import { Eye, EyeOff, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { Badge, Button, Card, FormField, Toast } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";
import { ADMIN_PORTAL_MARKER, useAdminStore } from "./adminStore.js";

export default function AdminLoginPage() {
  const navigate = useNavigate();
  const setPreAuth = useAdminStore((s) => s.setPreAuth);
  const setAdminSession = useAdminStore((s) => s.setAdminSession);
  const preAuthToken = useAdminStore((s) => s.preAuthToken);

  const [step, setStep] = useState("password"); // password | change_pwd | totp_setup | totp_verify | recovery_codes
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [showPwd, setShowPwd] = useState(false);
  const [code, setCode] = useState("");
  const [useRecovery, setUseRecovery] = useState(false);
  const [qrDataUrl, setQrDataUrl] = useState("");
  const [provisioningUri, setProvisioningUri] = useState("");
  const [recoveryCodes, setRecoveryCodes] = useState([]);
  const [pendingTokenData, setPendingTokenData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const data = await adminRequest("/admin/auth/login", {
        method: "POST",
        body: { email: email.trim(), password },
        tokenOverride: "",
      });
      setPreAuth({ token: data.pre_auth_token, email: email.trim() });
      if (data.must_change_password) {
        setStep("change_pwd");
      } else if (!data.totp_enabled) {
        const setup = await adminRequest("/admin/auth/totp/setup", {
          method: "POST",
          tokenOverride: data.pre_auth_token,
        });
        setQrDataUrl(setup.qr_code_data_url);
        setProvisioningUri(setup.provisioning_uri);
        setStep("totp_setup");
      } else {
        setStep("totp_verify");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setError("");
    if (newPassword.length < 12) {
      setError("New password must be at least 12 characters.");
      return;
    }
    setBusy(true);
    try {
      const data = await adminRequest("/admin/auth/change-password", {
        method: "POST",
        body: { current_password: password, new_password: newPassword },
        tokenOverride: preAuthToken,
      });
      const nextPre = data.pre_auth_token || preAuthToken;
      setPreAuth({ token: nextPre, email: email.trim() });
      setPassword(newPassword);
      const setup = await adminRequest("/admin/auth/totp/setup", {
        method: "POST",
        tokenOverride: nextPre,
      });
      setQrDataUrl(setup.qr_code_data_url);
      setProvisioningUri(setup.provisioning_uri);
      setStep("totp_setup");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyTotp = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const body = useRecovery
        ? { recovery_code: code.trim() }
        : { code: code.trim() };
      const data = await adminRequest("/admin/auth/totp/verify", {
        method: "POST",
        body,
        tokenOverride: preAuthToken,
      });
      if (Array.isArray(data.recovery_codes) && data.recovery_codes.length > 0) {
        setRecoveryCodes(data.recovery_codes);
        setPendingTokenData(data);
        setStep("recovery_codes");
        return;
      }
      setAdminSession({
        accessToken: data.access_token,
        email: data.email || email.trim(),
        expiresIn: data.expires_in || 1800,
      });
      navigate("/admin", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const finishAfterRecoveryCodes = () => {
    if (!pendingTokenData) return;
    setAdminSession({
      accessToken: pendingTokenData.access_token,
      email: pendingTokenData.email || email.trim(),
      expiresIn: pendingTokenData.expires_in || 1800,
    });
    navigate("/admin", { replace: true });
  };

  return (
    <div
      data-portal-marker={ADMIN_PORTAL_MARKER}
      className="flex min-h-screen flex-col bg-page text-ink"
    >
      <div className="bg-admin-warn px-4 py-1.5 text-center text-xs font-semibold uppercase tracking-widest text-white">
        ADMIN — Privileged Sign-In (Desktop only)
      </div>

      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-4 py-12">
        <div className="mb-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-control bg-admin-800 text-white">
              <ShieldCheck className="h-6 w-6" aria-hidden="true" />
            </span>
            <div>
              <Badge module="admin" tone="warn">ADMIN</Badge>
              <h1 className="mt-1 text-2xl font-semibold text-admin-800">DigiLEx Admin Portal</h1>
            </div>
          </div>
          <ThemeToggle module="admin" />
        </div>

        <Card module="admin" className="p-6">
          {error ? <div className="mb-4"><Toast module="admin" tone="error" message={error} /></div> : null}

          {step === "password" ? (
            <form onSubmit={handlePasswordSubmit} className="flex flex-col gap-4">
              <FormField id="admin-email" label="Admin email" module="admin" required>
                <input
                  id="admin-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="ui-input"
                  required
                />
              </FormField>
              <FormField id="admin-password" label="Password" module="admin" required>
                <div className="relative">
                  <input
                    id="admin-password"
                    type={showPwd ? "text" : "password"}
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="ui-input pr-12"
                    required
                  />
                  <button
                    type="button"
                    aria-label={showPwd ? "Hide password" : "Show password"}
                    onClick={() => setShowPwd((v) => !v)}
                    className="absolute inset-y-0 right-0 flex min-h-[48px] min-w-[48px] items-center justify-center text-ink-3"
                  >
                    {showPwd ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </FormField>
              <Button type="submit" module="admin" size="lg" disabled={busy}>
                {busy ? "Checking..." : "Continue"}
              </Button>
            </form>
          ) : null}

          {step === "change_pwd" ? (
            <form onSubmit={handleChangePassword} className="flex flex-col gap-4">
              <p className="text-sm text-ink-2">
                First login requires changing your initial password (at least 12 characters).
              </p>
              <FormField id="admin-new-pwd" label="New password" module="admin" required>
                <input
                  id="admin-new-pwd"
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="ui-input"
                  minLength={12}
                  required
                />
              </FormField>
              <Button type="submit" module="admin" size="lg" disabled={busy}>
                {busy ? "Updating..." : "Update password & set up 2FA"}
              </Button>
            </form>
          ) : null}

          {step === "totp_setup" || step === "totp_verify" ? (
            <form onSubmit={handleVerifyTotp} className="flex flex-col gap-4">
              {step === "totp_setup" && qrDataUrl ? (
                <div className="flex flex-col items-center gap-3 rounded-card border border-line bg-sunken/50 p-4">
                  <p className="text-center text-sm text-ink-2">
                    Scan this QR code in Google Authenticator, Authy, or Microsoft Authenticator.
                  </p>
                  <img src={qrDataUrl} alt="TOTP Setup QR Code" className="h-44 w-44 rounded-control bg-white p-2" />
                  <p className="w-full break-all font-mono text-[11px] text-ink-3">{provisioningUri}</p>
                </div>
              ) : null}

              <FormField
                id="admin-totp-code"
                label={useRecovery ? "Recovery code" : "6-digit authentication code"}
                module="admin"
                required
              >
                <input
                  id="admin-totp-code"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder={useRecovery ? "XXXX-XXXX" : "123456"}
                  className="ui-input font-mono"
                  required
                />
              </FormField>

              <Button type="submit" module="admin" size="lg" disabled={busy}>
                {busy ? "Verifying..." : "Verify & enter admin portal"}
              </Button>

              {step === "totp_verify" ? (
                <button
                  type="button"
                  onClick={() => {
                    setUseRecovery((v) => !v);
                    setCode("");
                  }}
                  className="min-h-[48px] text-sm font-medium text-admin-800 underline"
                >
                  {useRecovery ? "Use 6-digit authenticator code instead" : "Use a single-use recovery code"}
                </button>
              ) : null}
            </form>
          ) : null}

          {step === "recovery_codes" ? (
            <div className="flex flex-col gap-4">
              <p className="text-sm font-medium text-ink">
                Save these 10 single-use recovery codes now. They will never be shown again.
              </p>
              <div className="grid grid-cols-2 gap-2 rounded-card border border-line bg-sunken p-3 font-mono text-xs text-ink">
                {recoveryCodes.map((rc) => (
                  <div key={rc}>{rc}</div>
                ))}
              </div>
              <Button module="admin" size="lg" onClick={finishAfterRecoveryCodes}>
                I have saved my codes — continue
              </Button>
            </div>
          ) : null}
        </Card>
      </main>
    </div>
  );
}
