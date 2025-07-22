import React, { useState, useEffect } from 'react';
import { Box, IconButton, LinearProgress } from '@mui/material';
import { statusIcon } from './PipelineIcons';
import { createJob, cancelJob } from '../api/jobs';
import type { Pipeline } from '../types';
import CloseIcon from '@mui/icons-material/Close';

interface Props {
  pipeline: Pipeline;
}

const PipelineStatusButton: React.FC<Props> = ({ pipeline }) => {
  const [progress, setProgress] = useState(0);
  const [cancelling, setCancelling] = useState(false);
  const [progressInterval, setProgressInterval] = useState<ReturnType<typeof setInterval> | null>(null);
  const [showCancel, setShowCancel] = useState(false);

  useEffect(() => {
    if (pipeline.status_type === 'running' && !progressInterval) {
      setProgress(0);
      const interval = setInterval(() => {
        setProgress(prev => {
          if (prev >= 100) {
            clearInterval(interval);
            setProgressInterval(null);
            return 100;
          }
          return prev + 10;
        });
      }, 400);
      setProgressInterval(interval);
    } else if (pipeline.status_type !== 'running' && progressInterval) {
      clearInterval(progressInterval);
      setProgressInterval(null);
      setProgress(0);
    }
    return () => {
      if (progressInterval) {
        clearInterval(progressInterval);
        setProgressInterval(null);
      }
    };
  }, [pipeline.status_type]);

  const handleStatusClick = async () => {
    if (pipeline.status_type === 'ready') {
      try {
        await createJob({ pipeline_uuid: pipeline.pipeline_uuid });
      } catch (err) {
        // Optionally show error
      }
    }
    if (pipeline.status_type === 'queued' && !cancelling) {
      setCancelling(true);
      try {
        await cancelJob({ pipeline_uuid: pipeline.pipeline_uuid });
      } catch (err) {
        // Optionally show error
      } finally {
        setCancelling(false);
      }
    }
  };

  return (
    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      {(pipeline.status_type === 'ready' || pipeline.status_type === 'queued') ? (
        <IconButton
          onClick={handleStatusClick}
          title={pipeline.status_type === 'ready' ? 'Run Pipeline' : 'Cancel'}
          aria-label={pipeline.status_type === 'ready' ? 'Run Pipeline' : 'Cancel'}
          disabled={cancelling}
          onMouseEnter={pipeline.status_type === 'queued' ? () => setShowCancel(true) : undefined}
          onMouseLeave={pipeline.status_type === 'queued' ? () => setShowCancel(false) : undefined}
        >
          {pipeline.status_type === 'queued' && showCancel ? <CloseIcon color="error" /> : statusIcon(pipeline.status_type)}
        </IconButton>
      ) : (
        statusIcon(pipeline.status_type)
      )}
      {pipeline.status_type === 'running' && (
        <Box sx={{ width: 100, ml: 2 }}>
          <LinearProgress variant="determinate" value={progress} />
        </Box>
      )}
    </Box>
  );
};

export default PipelineStatusButton;
