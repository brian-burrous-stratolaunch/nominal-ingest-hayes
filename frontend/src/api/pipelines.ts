import axios from 'axios';
import type { Pipeline } from '../Dashboard';

const apiUrl = import.meta.env.VITE_API_URL;

export const fetchPipelines = async (): Promise<Pipeline[]> => {
  const response = await axios.get(`${apiUrl}/pipelines/`);
  return response.data as Pipeline[];
};
