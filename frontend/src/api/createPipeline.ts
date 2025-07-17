import axios from 'axios';
import type { Pipeline } from '../types';

const apiUrl = import.meta.env.VITE_API_URL;

export interface CreatePipelineInput {
  pipeline_name: string;
  dataset_rid: string;
  source_directory: string;
  recurring: boolean;
  asset_type: string;
  dataset_type: string;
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
    asset_id: generateUUID(),
    status_type: 'ready',
  };
  const response = await axios.post(`${apiUrl}/pipelines/`, payload);
  return response.data as Pipeline;
};
