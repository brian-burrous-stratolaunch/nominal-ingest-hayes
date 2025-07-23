// Fetch all datasets from the backend
export interface Dataset {
  rid: string;
  name?: string;
  [key: string]: any;
}

export async function fetchDatasets(): Promise<Dataset[]> {
  const apiUrl = import.meta.env.VITE_API_URL || '';
  const res = await fetch(`${apiUrl}/datasets`);
  if (!res.ok) throw new Error('Failed to fetch datasets');
  return res.json();
}
