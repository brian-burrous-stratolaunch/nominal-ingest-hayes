import { fetchPipelines, updatePipeline, deletePipeline } from '../api/pipelines';
import { createWebSocket } from '../api/websocket';
import React, { useEffect, useState, useCallback, useRef } from 'react';
import ModifyPipelineDialog from '../dialogs/ModifyPipelineDialog';
import { Typography, CircularProgress, Button, Box, Backdrop, Snackbar } from '@mui/material';
import Alert from './Alert';
import CreatePipelineDialog from '../dialogs/CreatePipelineDialog';
import type { Pipeline } from '../types';
import PipelineSection from './PipelineSection';

const Dashboard: React.FC = () => {
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorOpen, setErrorOpen] = useState(false);

  const loadPipelines = useCallback(() => {
    setLoading(true);
    setError(null);
    fetchPipelines()
      .then((data) => {
        setPipelines(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch((err) => {
        const msg = err?.response?.data?.detail || err?.message || 'Failed to load pipelines. Please try again.';
        setError(msg);
        setErrorOpen(true);
        setLoading(false);
      });
  }, []);


  // Send a refresh message to the WebSocket server
  const sendRefresh = useCallback(() => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send('refresh');
    }
  }, []);

  // Archive handler
  const handleArchive = async (pipeline: Pipeline) => {
    setError(null);
    try {
      await updatePipeline(pipeline.pipeline_uuid, pipeline);
      loadPipelines();
      sendRefresh();
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || 'Failed to archive pipeline. Please try again.';
      setError(msg);
      setErrorOpen(true);
    }
  };

  // Delete handler
  const handleDelete = async (pipeline: Pipeline) => {
    setError(null);
    try {
      await deletePipeline(pipeline.pipeline_uuid);
      loadPipelines();
      sendRefresh();
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || 'Failed to delete pipeline. Please try again.';
      setError(msg);
      setErrorOpen(true);
    }
  };

  // Modify handler (placeholder)
  const [modifyDialogOpen, setModifyDialogOpen] = useState(false);
  const [selectedPipeline, setSelectedPipeline] = useState<Pipeline | null>(null);

  const handleModify = (pipeline: Pipeline) => {
    setSelectedPipeline(pipeline);
    setModifyDialogOpen(true);
  };

  const handleModified = async (updated: any) => {
    setError(null);
    try {
      // Call backend API to update pipeline
      await updatePipeline(selectedPipeline!.pipeline_uuid, updated);
      loadPipelines();
      sendRefresh();
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || 'Failed to modify pipeline.';
      setError(msg);
      setErrorOpen(true);
    }
  };

  // WebSocket setup for real-time refresh
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    loadPipelines();
    wsRef.current = createWebSocket((data) => {
      if (data === 'refresh') {
        loadPipelines();
      }
    });
    return () => {
      wsRef.current?.close();
    };
  }, [loadPipelines]);


  // Loading spinner overlay
  const loadingSpinner = (
    <Backdrop open={loading} sx={{ color: '#fff', zIndex: (theme) => theme.zIndex.drawer + 1 }}>
      <CircularProgress color="inherit" />
    </Backdrop>
  );

  const active = pipelines.filter((p) => !p.archived);
  const archived = pipelines.filter((p) => p.archived);

  return (
    <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'flex-start', justifyContent: 'flex-start', width: '100%', pl: { xs: 2, sm: 4, md: 8 }, mr: 'auto', py: 4, boxSizing: 'border-box' }}>
      {loadingSpinner}
      <Snackbar
        open={errorOpen && !!error}
        autoHideDuration={6000}
        onClose={() => setErrorOpen(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert onClose={() => setErrorOpen(false)} severity="error" sx={{ width: '100%' }}>
          {error}
        </Alert>
      </Snackbar>
      <Typography variant="h3" gutterBottom align="left" sx={{ fontWeight: 700, mb: 3, pl: 0, mr: 'auto' }}>
        Nominal Ingest Dashboard
      </Typography>
      <Box sx={{ display: 'flex', justifyContent: 'flex-start', mb: 2, pl: 0, mr: 'auto' }}>
        <Button variant="contained" size="large" onClick={() => setDialogOpen(true)}>
          Create Pipeline
        </Button>
      </Box>
      <CreatePipelineDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        onCreated={() => {
          loadPipelines();
          sendRefresh();
        }}
      />
      <PipelineSection
        title="Active Pipelines"
        pipelines={active}
        onArchive={handleArchive}
        onDelete={handleDelete}
        onModify={handleModify}
      />
      <PipelineSection
        title="Archived Pipelines"
        pipelines={archived}
        onArchive={handleArchive}
        onDelete={handleDelete}
        onModify={handleModify}
      />
      {selectedPipeline && (
        <ModifyPipelineDialog
          open={modifyDialogOpen}
          onClose={() => setModifyDialogOpen(false)}
          pipeline={selectedPipeline}
          onModified={handleModified}
        />
      )}
    </Box>
  );
};

export default Dashboard;
