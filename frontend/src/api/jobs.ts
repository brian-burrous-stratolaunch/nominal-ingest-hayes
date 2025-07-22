import axios from 'axios';
import { apiUrl } from './pipelines';

export interface CreateJobInput {
  pipeline_uuid: string;
}

export interface CreateJobResponse {
  job_id: string;
  status: string;
}

export const createJob = async (input: CreateJobInput): Promise<CreateJobResponse> => {
  const response = await axios.post(`${apiUrl}/jobs/`, input);
  return response.data as CreateJobResponse;
};

export interface CancelJobInput {
  pipeline_uuid: string;
}

export const cancelJob = async (input: CancelJobInput): Promise<{ status: string }> => {
  const response = await axios.post(`${apiUrl}/jobs/cancel`, input);
  return response.data;
};
