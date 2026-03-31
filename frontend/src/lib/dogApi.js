import axios from "axios";

export const getDogBreedsDirect = async ({ limit = 10, page = 0 } = {}) => {
  const response = await axios.get("https://api.thedogapi.com/v1/breeds", {
    headers: {
      "x-api-key": process.env.REACT_APP_DOG_API_KEY || "",
    },
    params: { limit, page },
  });
  return response.data;
};

export const getDogBreedsViaBackend = async ({ API, limit = 10, page = 0, q = "" }) => {
  const response = await axios.get(`${API}/dog-api/breeds`, {
    params: { limit, page, q: q || undefined },
  });
  return response.data?.results || [];
};

