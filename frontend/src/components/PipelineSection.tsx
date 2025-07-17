import React, { useState } from 'react';
import { Typography, Paper, Box } from '@mui/material';
import type { Pipeline } from '../types';
import PipelineHeader from './PipelineHeader';
import PipelineRow from './PipelineRow';

type PipelineSectionProps = {
  title: string;
  pipelines: Pipeline[];
  onArchive: (pipeline: Pipeline) => void;
  onDelete: (pipeline: Pipeline) => void;
  onModify: (pipeline: Pipeline) => void;
};

const PipelineSection: React.FC<PipelineSectionProps> = ({ title, pipelines, onArchive, onDelete, onModify }) => {
  const [anchorEls, setAnchorEls] = useState<{ [key: string]: HTMLElement | null }>({});

  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>, pipelineId: string) => {
    setAnchorEls((prev) => ({ ...prev, [pipelineId]: event.currentTarget }));
  };
  const handleMenuClose = (pipelineId: string) => {
    setAnchorEls((prev) => ({ ...prev, [pipelineId]: null }));
  };

  return (
    <Box sx={{ mb: 4, width: '100%', pr: { xs: 2, sm: 4, md: 8 } }}>
      <Typography variant="h5" gutterBottom sx={{ fontWeight: 600, mb: 2, textAlign: 'left' }}>{title}</Typography>
      <Paper elevation={3} sx={{ width: '100%', boxSizing: 'border-box', borderRadius: 3, overflowX: 'auto' }}>
        <PipelineHeader />
        {pipelines.length === 0 ? (
          <Box sx={{ p: 4, textAlign: 'center', color: 'text.secondary', fontStyle: 'italic' }}>
            No pipelines to display.
          </Box>
        ) : (
          pipelines.map((pipeline) => (
            <PipelineRow
              key={pipeline.pipeline_uuid}
              pipeline={pipeline}
              anchorEl={anchorEls[pipeline.pipeline_uuid]}
              onMenuOpen={handleMenuOpen}
              onMenuClose={handleMenuClose}
              onArchive={onArchive}
              onDelete={onDelete}
              onModify={onModify}
            />
          ))
        )}
      </Paper>
    </Box>
  );
};

export default PipelineSection;
