import axios from 'axios';
import type { Pipeline } from '../types';

export const apiUrl = import.meta.env.VITE_API_URL;

export interface CreatePipelineInput {
  pipeline_name: string;
  dataset_rid: string;
  source_directory: string;
  recurring: boolean;
  asset_id: number | '';
  asset_type: string;
  dataset_type: string;
  test_type: string;
}

function generateUUID() {
  // Simple UUID v4 generator
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
    const r = (Math.random() * 16) | 0,
      v = c === 'x' ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

export const createPipeline = async (input: CreatePipelineInput): Promise<Pipeline> => {
  const payload = {
    ...input,
    ingest_uuid: generateUUID(),
    status_type: 'ready',
  };
  const response = await axios.post(`${apiUrl}/pipelines/`, payload);
  return response.data as Pipeline;
};

// Fetch pipelines
export const fetchPipelines = async (): Promise<Pipeline[]> => {
  const response = await axios.get(`${apiUrl}/pipelines/`);
  return response.data as Pipeline[];
};

// Update pipeline (requires full object)
export const updatePipeline = async (pipeline_uuid: string, pipeline: Pipeline) => {
  // Remove pipeline_uuid from body if present, backend expects it in URL only
  const { pipeline_uuid: _uuid, ...body } = pipeline;
  await axios.put(`${apiUrl}/pipelines/${pipeline_uuid}`, body);
};

// Delete pipeline
export const deletePipeline = async (pipeline_uuid: string) => {
  await axios.delete(`${apiUrl}/pipelines/${pipeline_uuid}`);
};
