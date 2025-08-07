// Shared types and helpers for pipelines and components

export interface Pipeline {
  pipeline_uuid: string;
  pipeline_name: string;
  dataset_rid: string;
  source_directory: string;
  recurring: boolean;
  archived: boolean;
  last_ingest_time: string | null;
  last_scan_time: string | null;
  status_type: string;
  asset_type: string;
  asset_id: number | '';
  dataset_type: string;
  test_type: string;
}

export const pipelineFields = [
  { key: 'status_type', label: 'Status' },
  { key: 'pipeline_name', label: 'Name' },
  { key: 'source_directory', label: 'Source Directory' },
  { key: 'recurring', label: 'Recurring' },
  { key: 'last_ingest_time', label: 'Last Ingest' },
  { key: 'last_scan_time', label: 'Last Scan' },
  { key: 'asset_type', label: 'Asset Type' },
  { key: 'asset_id', label: 'Asset ID' },
  { key: 'dataset_type', label: 'Dataset Type' },
  { key: 'test_type', label: 'Test Type' },
];
