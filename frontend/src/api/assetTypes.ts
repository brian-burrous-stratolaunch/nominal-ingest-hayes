// API functions for fetching asset types and dataset types

const apiUrl = import.meta.env.VITE_API_URL || '';

export async function fetchAssetTypes(): Promise<string[]> {
  const res = await fetch(`${apiUrl}/pipelines/asset_types`);
  if (!res.ok) throw new Error('Failed to fetch asset types');
  return res.json();
}

export async function fetchDatasetTypes(): Promise<string[]> {
  const res = await fetch(`${apiUrl}/pipelines/dataset_types`);
  if (!res.ok) throw new Error('Failed to fetch dataset types');
  return res.json();
}
