import { QRCodeSVG } from "qrcode.react";

const AdopterQR = ({ adoptionId }) => {
  const token = (adoptionId || "").slice(-12);
  const qrData = JSON.stringify({
    type: "PET_ADOPTION_HANDOVER",
    id: adoptionId,
    token,
  });

  return (
    <div className="flex flex-col items-center rounded-xl border border-[#DBE4EE] bg-white p-6 shadow-sm">
      <h3 className="mb-4 text-lg font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>
        Show this to the Shelter
      </h3>
      <QRCodeSVG value={qrData} size={220} level="H" includeMargin />
      <p className="mt-4 max-w-sm text-center text-sm text-slate-500">
        This code verifies pickup and securely transfers the digital pet passport.
      </p>
      <p className="mt-2 text-[11px] text-slate-400">Adoption ID: {adoptionId}</p>
    </div>
  );
};

export default AdopterQR;
