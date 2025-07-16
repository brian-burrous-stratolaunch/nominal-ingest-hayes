import { fetchPipelines } from './api/pipelines';
import React, { useEffect, useState } from 'react';
import { Container, Typography, Paper, CircularProgress } from '@mui/material';
import Grid from '@mui/material/Grid';

export interface Pipeline {
  pipeline_uuid: string;
  pipeline_name: string;
  dataset_name: string;
  source_directory: string;
  recurring: boolean;
  archived: boolean;
  last_ingest_time: string | null;
  last_scan_time: string | null;
  status_type: string;
  asset_type: string;
  asset_id: string;
  dataset_type: string;
}

const PipelineSection: React.FC<{ title: string; pipelines: Pipeline[] }> = ({ title, pipelines }) => (
  <Container sx={{ mb: 4 }}>
    <Typography variant="h5" gutterBottom>{title}</Typography>
    <Grid container spacing={2}>
      {pipelines.map((pipeline) => (
        <Grid key={pipeline.pipeline_uuid} size={{ xs: 12, md: 6, lg: 4 }}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6">{pipeline.pipeline_name}</Typography>
            <Typography variant="body2">Dataset: {pipeline.dataset_name}</Typography>
            <Typography variant="body2">Source: {pipeline.source_directory}</Typography>
            <Typography variant="body2">Recurring: {pipeline.recurring ? 'Yes' : 'No'}</Typography>
            <Typography variant="body2">Last Ingest: {pipeline.last_ingest_time || 'N/A'}</Typography>
            <Typography variant="body2">Last Scan: {pipeline.last_scan_time || 'N/A'}</Typography>
            <Typography variant="body2">Status: {pipeline.status_type}</Typography>
            <Typography variant="body2">Asset Type: {pipeline.asset_type}</Typography>
            <Typography variant="body2">Asset ID: {pipeline.asset_id}</Typography>
            <Typography variant="body2">Dataset Type: {pipeline.dataset_type}</Typography>
          </Paper>
        </Grid>
      ))}
    </Grid>
  </Container>
);

const Dashboard: React.FC = () => {
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void fetchPipelines().then((data) => {
      setPipelines(Array.isArray(data) ? data : []);
      setLoading(false);
    });
  }, []);

  if (loading) return <Container sx={{ mt: 4 }}><CircularProgress /></Container>;

  const active = pipelines.filter((p) => !p.archived);
  const archived = pipelines.filter((p) => p.archived);

  return (
    <Container sx={{ mt: 4 }}>
      <Typography variant="h4" gutterBottom>Dashboard</Typography>
      <PipelineSection title="Active Pipelines" pipelines={active} />
      <PipelineSection title="Archived Pipelines" pipelines={archived} />
    </Container>
  );
};

export default Dashboard;
