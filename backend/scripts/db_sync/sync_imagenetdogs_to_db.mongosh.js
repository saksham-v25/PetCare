// Sync pet records with Stanford ImageNetDogs image links.
// - Adds working image URLs from:
//   http://vision.stanford.edu/aditya86/ImageNetDogs/images/
// - Rewrites weak/missing descriptions with cleaner text.
// - Removes records that still do not have a working image.
//
// Usage:
//   mongosh "mongodb://localhost:27017/pet_adoption_db" --file sync_imagenetdogs_to_db.mongosh.js

const BASE = "http://vision.stanford.edu/aditya86/ImageNetDogs/images/";

function normalize(text) {
  return String(text || "")
    .toLowerCase()
    .replace(/[_-]+/g, " ")
    .replace(/[^a-z0-9 ]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function titleCase(text) {
  return String(text || "")
    .split(" ")
    .filter(Boolean)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
    .join(" ");
}

function parseBreedFromDir(dirName) {
  // Example: n02099712-Labrador_retriever/
  const clean = String(dirName || "").replace(/\/+$/, "");
  const noPrefix = clean.replace(/^n\d+-/, "");
  return titleCase(noPrefix.replace(/_/g, " "));
}

function descriptionFor(breed, age, gender) {
  const ageText = Number.isFinite(Number(age)) ? `${age} year${Number(age) === 1 ? "" : "s"} old` : "young";
  const genderText = gender ? String(gender).toLowerCase() : "pet";
  const b = breed || "dog";
  const templates = [
    `${b} is a ${ageText}, ${genderText} companion with a gentle and friendly nature.`,
    `${b} loves daily walks, human company, and settles well in a caring home.`,
    `${b} is social, alert, and would thrive with regular playtime and affection.`,
    `${b} has a calm temperament and is looking for a safe, loving family.`,
  ];
  return templates[Math.floor(Math.random() * templates.length)];
}

function pickRandom(arr) {
  if (!arr || !arr.length) return null;
  return arr[Math.floor(Math.random() * arr.length)];
}

async function isWorkingImage(url) {
  if (!url) return false;
  try {
    const r = await fetch(url, { method: "HEAD", redirect: "follow" });
    const ct = String(r.headers.get("content-type") || "").toLowerCase();
    if (r.ok && ct.includes("image")) return true;
  } catch (_) {}
  try {
    const r = await fetch(url, { method: "GET", redirect: "follow" });
    const ct = String(r.headers.get("content-type") || "").toLowerCase();
    return r.ok && ct.includes("image");
  } catch (_) {
    return false;
  }
}

async function scrapeBreedDirectories() {
  const resp = await fetch(BASE);
  if (!resp.ok) throw new Error(`Failed to fetch ImageNetDogs index (${resp.status})`);
  const html = await resp.text();
  const dirs = [];
  const re = /href="(n\d+-[^"\/]+\/)"/g;
  let m;
  while ((m = re.exec(html)) !== null) {
    dirs.push(m[1]);
  }
  return [...new Set(dirs)];
}

async function scrapeImagesForDir(dir) {
  const url = `${BASE}${dir}`;
  const resp = await fetch(url);
  if (!resp.ok) return [];
  const html = await resp.text();
  const paths = [];
  const re = /href="([^"]+\.jpg)"/gi;
  let m;
  while ((m = re.exec(html)) !== null) {
    const file = m[1];
    paths.push(`${url}${file}`);
  }
  return [...new Set(paths)];
}

async function buildBreedImageMap() {
  const dirs = await scrapeBreedDirectories();
  const map = [];
  for (const dir of dirs) {
    const breed = parseBreedFromDir(dir);
    const urls = await scrapeImagesForDir(dir);
    if (urls.length) {
      map.push({
        dir,
        breed,
        breedNorm: normalize(breed),
        urls,
      });
    }
  }
  return map;
}

function matchBreedUrls(petBreed, breedMap) {
  const target = normalize(petBreed);
  if (!target) return null;

  // Exact normalized match
  const exact = breedMap.find((b) => b.breedNorm === target);
  if (exact) return exact.urls;

  // Token overlap match
  const tokens = target.split(" ").filter((t) => t.length > 2);
  let best = null;
  let bestScore = 0;
  for (const item of breedMap) {
    let score = 0;
    for (const t of tokens) {
      if (item.breedNorm.includes(t)) score += 1;
    }
    if (score > bestScore) {
      best = item;
      bestScore = score;
    }
  }
  return bestScore > 0 ? best.urls : null;
}

async function run() {
  const pets = db.pets.find({}, { _id: 0 }).toArray();
  if (!pets.length) {
    print("No pets found.");
    return;
  }

  print("Scraping Stanford ImageNetDogs directories...");
  const breedMap = await buildBreedImageMap();
  const allUrls = breedMap.flatMap((b) => b.urls);
  if (!allUrls.length) {
    throw new Error("No image URLs were discovered from ImageNetDogs.");
  }
  print(`Discovered ${breedMap.length} breeds and ${allUrls.length} image URLs.`);

  let imageUpdated = 0;
  let textUpdated = 0;

  for (const pet of pets) {
    const updates = {};

    const currentImage = String(pet.image || "").trim();
    let validCurrent = false;
    if (currentImage) {
      validCurrent = await isWorkingImage(currentImage);
    }

    if (!validCurrent) {
      const breedUrls = matchBreedUrls(pet.breed, breedMap);
      const candidate = pickRandom(breedUrls && breedUrls.length ? breedUrls : allUrls);
      if (candidate) {
        updates.image = candidate;
        updates.image_source = "stanford_imagenetdogs";
        imageUpdated += 1;
      }
    }

    const existingDescription = String(pet.description || "").trim();
    const weakDescription =
      !existingDescription ||
      existingDescription.length < 20 ||
      /^(n\/a|na|none|null|test|sample)$/i.test(existingDescription);
    if (weakDescription) {
      updates.description = descriptionFor(pet.breed, pet.age, pet.gender);
      textUpdated += 1;
    }

    if (Object.keys(updates).length) {
      db.pets.updateOne({ id: pet.id }, { $set: updates });
    }
  }

  // Final cleanup: remove any record without a working image.
  const refreshed = db.pets.find({}, { _id: 0, id: 1, image: 1, name: 1 }).toArray();
  let removed = 0;
  for (const pet of refreshed) {
    const img = String(pet.image || "").trim();
    const ok = await isWorkingImage(img);
    if (!ok) {
      db.pets.deleteOne({ id: pet.id });
      removed += 1;
    }
  }

  const finalCount = db.pets.countDocuments({});
  print(
    `Sync complete. image_updated=${imageUpdated}, text_updated=${textUpdated}, removed_no_image=${removed}, final_count=${finalCount}`
  );
}

run()
  .then(() => {})
  .catch((err) => {
    print(`Sync failed: ${err.message || err}`);
    quit(1);
  });

