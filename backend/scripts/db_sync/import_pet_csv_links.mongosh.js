// Usage:
//   set CSV_PATH=... && set SHELTER_EMAIL=... && mongosh "<MONGO_URL>/<DB_NAME>" --file import_pet_csv_links.mongosh.js
//
// This script imports rows from CSV only when `images` URL is reachable and content-type is image/*.

const fs = require("fs");

const csvPath = process.env.CSV_PATH;
const shelterEmail = process.env.SHELTER_EMAIL || "shelter2@petcare.com";

if (!csvPath) {
  throw new Error("CSV_PATH env var is required");
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = "";
  let inQuotes = false;

  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];

    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
      continue;
    }

    if (ch === '"') {
      inQuotes = true;
      continue;
    }
    if (ch === ",") {
      row.push(field);
      field = "";
      continue;
    }
    if (ch === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
      continue;
    }
    if (ch !== "\r") {
      field += ch;
    }
  }

  if (field.length || row.length) {
    row.push(field);
    rows.push(row);
  }

  const header = rows[0] || [];
  return rows.slice(1).map((cells) => {
    const obj = {};
    for (let i = 0; i < header.length; i += 1) {
      obj[header[i]] = cells[i] ?? "";
    }
    return obj;
  });
}

function normalizeAge(ageRaw, unitRaw) {
  const ageValue = Number(ageRaw);
  if (!Number.isFinite(ageValue)) return 1;
  const unit = String(unitRaw || "").toLowerCase();
  if (unit === "month" || unit === "months") {
    return Math.max(0, Math.round(ageValue / 12));
  }
  return Math.max(0, Math.round(ageValue));
}

async function isWorkingImage(url) {
  if (!url) return false;
  try {
    const headResp = await fetch(url, { method: "HEAD", redirect: "follow" });
    const headType = String(headResp.headers.get("content-type") || "").toLowerCase();
    if (headResp.ok && headType.includes("image")) {
      return true;
    }
  } catch (_) {}

  try {
    const getResp = await fetch(url, { method: "GET", redirect: "follow" });
    const getType = String(getResp.headers.get("content-type") || "").toLowerCase();
    return getResp.ok && getType.includes("image");
  } catch (_) {
    return false;
  }
}

async function run() {
  const csvText = fs.readFileSync(csvPath, "utf8");
  const rows = parseCsv(csvText);

  let shelter = db.users.findOne(
    { email: shelterEmail, role: "shelter" },
    { id: 1, _id: 0 }
  );
  if (!shelter) {
    const shelterId = UUID().toString();
    db.users.insertOne({
      id: shelterId,
      name: "CSV Import Shelter",
      email: shelterEmail,
      password: "import-only-account",
      role: "shelter",
      approved: true,
      shelter_name: "CSV Import Shelter",
      location: "Mumbai",
      created_at: new Date().toISOString(),
    });
    shelter = { id: shelterId };
    print(`Created missing shelter account: ${shelterEmail}`);
  }

  let inserted = 0;
  let skippedBadLink = 0;
  let skippedDuplicate = 0;

  for (const row of rows) {
    const name = String(row.name || "").trim();
    const breed = String(row.breed || "").trim();
    const gender = String(row.gender || "Unknown").trim();
    const description = String(row.description || "").trim();
    const image = String(row.images || "").trim();
    const age = normalizeAge(row.age, row.ageUnit);

    if (!name || !breed || !image) {
      skippedBadLink += 1;
      continue;
    }

    const ok = await isWorkingImage(image);
    if (!ok) {
      skippedBadLink += 1;
      continue;
    }

    const existing = db.pets.findOne(
      { shelter_id: shelter.id, name: name, breed: breed },
      { id: 1, _id: 0 }
    );
    if (existing) {
      skippedDuplicate += 1;
      continue;
    }

    db.pets.insertOne({
      id: UUID().toString(),
      shelter_id: shelter.id,
      name,
      breed,
      age,
      gender: gender.charAt(0).toUpperCase() + gender.slice(1).toLowerCase(),
      health_status: "Healthy",
      adoption_status: "available",
      description,
      image,
      created_at: new Date().toISOString(),
      source_dataset: "pet_entry_csv",
      source_rel_path: csvPath,
    });
    inserted += 1;
  }

  print(
    `Import complete. inserted=${inserted}, skipped_bad_link=${skippedBadLink}, skipped_duplicate=${skippedDuplicate}`
  );
}

run()
  .then(() => {})
  .catch((err) => {
    print(`Import failed: ${err.message || err}`);
    quit(1);
  });
