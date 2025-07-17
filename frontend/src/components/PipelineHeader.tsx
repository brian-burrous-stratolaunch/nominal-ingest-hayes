import React from 'react';
import { Box } from '@mui/material';
import { pipelineFields } from '../types';

const PipelineHeader: React.FC = () => (
  <Box sx={{ display: 'flex', fontWeight: 600, bgcolor: 'background.paper', color: 'text.primary', p: 2, borderBottom: 1, borderColor: 'divider', width: '100%', minWidth: 120 * 10 + 56 }}>
    {pipelineFields.map(field => (
      <Box key={field.key} sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{field.label}</Box>
    ))}
    {/* No header for menu column */}
    <Box sx={{ width: 56, flexShrink: 0 }} />
  </Box>
);

export default PipelineHeader;
