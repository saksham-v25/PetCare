import { useEffect, useMemo } from "react";
import axios from "axios";
import { Html5QrcodeScanner } from "html5-qrcode";

const ShelterScanner = ({ API, onSuccess, onError }) => {
  const elementId = useMemo(
    () => `handover-scanner-${Math.random().toString(36).slice(2, 10)}`,
    []
  );

  useEffect(() => {
    const scanner = new Html5QrcodeScanner(
      elementId,
      { fps: 10, qrbox: { width: 220, height: 220 } },
      false
    );

    const handleScanSuccess = async (decodedText) => {
      try {
        const data = JSON.parse(decodedText);
        if (data?.type !== "PET_ADOPTION_HANDOVER" || !data?.id) {
          throw new Error("Invalid handover QR format");
        }

        await axios.post(`${API}/adoption/confirm-handover`, {
          adoption_id: data.id,
          qr_payload: decodedText,
        });
        onSuccess?.(data.id);
      } catch (err) {
        onError?.(err?.response?.data?.detail || err?.message || "Could not process scanned QR");
      }
    };

    scanner.render(handleScanSuccess, () => {});
    return () => {
      scanner.clear().catch(() => {});
    };
  }, [API, elementId, onError, onSuccess]);

  return <div id={elementId} className="w-full" />;
};

export default ShelterScanner;
