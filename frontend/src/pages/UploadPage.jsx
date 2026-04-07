import React, { useState, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useExpenses } from "../context/ExpenseContext";
import Button from "../components/Button";

const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp", "application/pdf"];
const MAX_SIZE_MB = 10;

const UploadPage = () => {
  const { uploadReceipt, uploading } = useExpenses();
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(null);
  const [progress, setProgress] = useState(0);

  const validateFile = (f) => {
    if (!ACCEPTED_TYPES.includes(f.type)) {
      return "Only JPG, PNG, WEBP, and PDF files are accepted.";
    }
    if (f.size > MAX_SIZE_MB * 1024 * 1024) {
      return `File size must be under ${MAX_SIZE_MB}MB.`;
    }
    return null;
  };

  const handleFile = useCallback((f) => {
    setError("");
    setSuccess(null);
    const err = validateFile(f);
    if (err) return setError(err);
    setFile(f);
    if (f.type.startsWith("image/")) {
      const reader = new FileReader();
      reader.onload = (e) => setPreview(e.target.result);
      reader.readAsDataURL(f);
    } else {
      setPreview(null);
    }
  }, []);

  const onDrop = useCallback(
    (e) => {
      e.preventDefault();
      setDragging(false);
      const dropped = e.dataTransfer.files[0];
      if (dropped) handleFile(dropped);
    },
    [handleFile]
  );

  const onDragOver = (e) => { e.preventDefault(); setDragging(true); };
  const onDragLeave = () => setDragging(false);

  const handleUpload = async () => {
    if (!file) return;
    setProgress(0);
    try {
      const result = await uploadReceipt(file, (pct) => setProgress(pct));
      setProgress(100);
      setSuccess(result);
      setTimeout(() => navigate("/expenses"), 2000);
    } catch (err) {
      setError(err?.detail || "Upload failed. Please try again.");
      setProgress(0);
    }
  };

  const reset = () => {
    setFile(null);
    setPreview(null);
    setError("");
    setSuccess(null);
    setProgress(0);
  };

  return (
    <div className="p-6 md:p-8 max-w-3xl mx-auto">
      {/* Header */}
      <div className="mb-8 animate-fade-up">
        <h1 className="font-display text-3xl font-bold text-white mb-1">Upload Receipt</h1>
        <p className="text-[#555566] text-sm">
          Our AI will extract expense data automatically
        </p>
      </div>

      {/* Success state */}
      {success && (
        <div className="mb-6 rounded-2xl border border-emerald-500/20 bg-emerald-500/5 p-6 text-center animate-fade-up">
          <div className="w-14 h-14 rounded-full bg-emerald-500/10 flex items-center justify-center mx-auto mb-4">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#34D399" strokeWidth="2">
              <polyline points="20 6 9 17 4 12" />
            </svg>
          </div>
          <h3 className="font-display text-xl font-bold text-white mb-1">Receipt Processed!</h3>
          <p className="text-[#555566] text-sm mb-3">
            Detected: <span className="text-[#C8F135] font-mono">₹{success.amount?.toFixed(2)}</span> ·{" "}
            {success.category} · {success.vendor}
          </p>
          <p className="text-xs text-[#333344]">Redirecting to expenses…</p>
        </div>
      )}

      {!success && (
        <>
          {/* Drop Zone */}
          <div
            onDrop={onDrop}
            onDragOver={onDragOver}
            onDragLeave={onDragLeave}
            onClick={() => !file && inputRef.current?.click()}
            className={`relative rounded-2xl border-2 border-dashed transition-all duration-200 cursor-pointer animate-fade-up ${
              dragging
                ? "border-[#C8F135] bg-[rgba(200,241,53,0.05)] shadow-[0_0_40px_rgba(200,241,53,0.1)]"
                : file
                ? "border-[rgba(200,241,53,0.3)] bg-[#111118] cursor-default"
                : "border-[rgba(255,255,255,0.08)] bg-[#111118] hover:border-[rgba(200,241,53,0.25)] hover:bg-[rgba(200,241,53,0.02)]"
            }`}
            style={{ animationDelay: "100ms", animationFillMode: "both" }}
          >
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPTED_TYPES.join(",")}
              className="hidden"
              onChange={(e) => e.target.files[0] && handleFile(e.target.files[0])}
            />

            {!file ? (
              <div className="flex flex-col items-center justify-center py-20 px-8 text-center">
                <div
                  className={`w-16 h-16 rounded-2xl mb-6 flex items-center justify-center transition-all ${
                    dragging ? "bg-[#C8F135] shadow-[0_0_30px_rgba(200,241,53,0.4)]" : "bg-[#1A1A24]"
                  }`}
                >
                  <svg
                    width="28"
                    height="28"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke={dragging ? "#0A0A0F" : "#8888AA"}
                    strokeWidth="1.8"
                  >
                    <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                </div>
                <p className="font-display font-bold text-white text-lg mb-2">
                  {dragging ? "Drop it here!" : "Drag & drop your receipt"}
                </p>
                <p className="text-[#555566] text-sm mb-5">
                  or{" "}
                  <span className="text-[#C8F135] hover:underline cursor-pointer">
                    browse files
                  </span>
                </p>
                <div className="flex gap-2 flex-wrap justify-center">
                  {["JPG", "PNG", "WEBP", "PDF"].map((t) => (
                    <span key={t} className="px-2.5 py-1 rounded-lg bg-[#1A1A24] text-xs text-[#555566] font-mono">
                      {t}
                    </span>
                  ))}
                  <span className="px-2.5 py-1 rounded-lg bg-[#1A1A24] text-xs text-[#555566] font-mono">
                    Max {MAX_SIZE_MB}MB
                  </span>
                </div>
              </div>
            ) : (
              <div className="p-6">
                {/* File preview */}
                <div className="flex items-start gap-5">
                  {preview ? (
                    <img
                      src={preview}
                      alt="Receipt preview"
                      className="w-32 h-40 object-cover rounded-xl border border-[rgba(255,255,255,0.08)] flex-shrink-0"
                    />
                  ) : (
                    <div className="w-32 h-40 rounded-xl bg-[#1A1A24] border border-[rgba(255,255,255,0.06)] flex items-center justify-center flex-shrink-0">
                      <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#8888AA" strokeWidth="1.5">
                        <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
                        <polyline points="14 2 14 8 20 8" />
                      </svg>
                    </div>
                  )}
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-white mb-1 truncate">{file.name}</p>
                    <p className="text-xs text-[#555566] mb-4 font-mono">
                      {file.type} · {(file.size / 1024).toFixed(1)} KB
                    </p>
                    <div className="space-y-2">
                      <FeatureRow label="AI Extraction" />
                      <FeatureRow label="Auto-categorization" />
                      <FeatureRow label="Vendor recognition" />
                    </div>
                  </div>
                </div>

                {/* Progress bar */}
                {(uploading || progress > 0) && (
                  <div className="mt-6">
                    <div className="flex justify-between text-xs mb-2">
                      <span className="text-[#8888AA]">
                        {progress < 100 ? "Analyzing receipt…" : "Complete!"}
                      </span>
                      <span className="font-mono text-[#C8F135]">{Math.round(Math.min(progress, 100))}%</span>
                    </div>
                    <div className="h-1.5 bg-[#1A1A24] rounded-full overflow-hidden">
                      <div
                        className="h-full bg-[#C8F135] rounded-full transition-all duration-300"
                        style={{ width: `${Math.min(progress, 100)}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Error */}
          {error && (
            <div className="mt-4 px-4 py-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm flex items-center gap-2">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z" />
              </svg>
              {error}
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 mt-6 animate-fade-up" style={{ animationDelay: "200ms", animationFillMode: "both" }}>
            {file && (
              <Button variant="secondary" size="lg" onClick={reset} disabled={uploading}>
                Remove
              </Button>
            )}
            <Button
              size="lg"
              fullWidth
              loading={uploading}
              disabled={!file || uploading}
              onClick={handleUpload}
              icon={
                !uploading && (
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M13 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V9z" />
                    <polyline points="13 2 13 9 20 9" />
                  </svg>
                )
              }
            >
              {uploading ? "Processing…" : "Process Receipt"}
            </Button>
          </div>

          {/* Tips */}
          <div
            className="mt-6 rounded-2xl bg-[#111118] border border-[rgba(255,255,255,0.06)] p-5 animate-fade-up"
            style={{ animationDelay: "300ms", animationFillMode: "both" }}
          >
            <p className="text-xs font-semibold uppercase tracking-widest text-[#555566] font-display mb-3">
              Tips for best results
            </p>
            <div className="space-y-2">
              {[
                "Ensure the receipt is fully visible and well-lit",
                "Flatten crumpled receipts before scanning",
                "Include the total amount and vendor name",
              ].map((tip, i) => (
                <div key={i} className="flex items-start gap-2.5">
                  <span className="text-[#C8F135] text-xs mt-0.5">✓</span>
                  <p className="text-xs text-[#555566]">{tip}</p>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};

const FeatureRow = ({ label }) => (
  <div className="flex items-center gap-2">
    <div className="w-4 h-4 rounded-full bg-[rgba(200,241,53,0.1)] flex items-center justify-center">
      <svg width="8" height="8" viewBox="0 0 24 24" fill="none" stroke="#C8F135" strokeWidth="3">
        <polyline points="20 6 9 17 4 12" />
      </svg>
    </div>
    <span className="text-xs text-[#8888AA]">{label}</span>
  </div>
);

export default UploadPage;
