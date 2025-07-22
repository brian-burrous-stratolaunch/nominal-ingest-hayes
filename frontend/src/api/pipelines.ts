import axios from 'axios';
import type { Pipeline } from '../types';

export const apiUrl = import.meta.env.VITE_API_URL;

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
