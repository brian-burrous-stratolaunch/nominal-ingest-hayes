import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';
import AutorenewIcon from '@mui/icons-material/Autorenew';
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import ArchiveIcon from '@mui/icons-material/Archive';
import RadioButtonUncheckedIcon from '@mui/icons-material/RadioButtonUnchecked';

import React from 'react';

export const statusIcon = (status: string) => {
  switch (status) {
    case 'done':
      return <CheckCircleIcon color="success" titleAccess="Done" />;
    case 'error':
      return <ErrorIcon color="error" titleAccess="Error" />;
    case 'running':
      return (
        <span style={{ display: 'inline-flex', animation: 'spin 1s linear infinite' }}>
          <AutorenewIcon color="primary" titleAccess="Running" />
        </span>
      );
    case 'queued':
      return <HourglassEmptyIcon color="warning" titleAccess="Queued" />;
    case 'ready':
      return <PlayArrowIcon color="info" titleAccess="Ready" />;
    case 'archive':
    case 'archived':
      return <ArchiveIcon color="action" titleAccess="Archived" />;
    default:
      return <RadioButtonUncheckedIcon color="disabled" titleAccess={status} />;
  }
};

// Add global CSS for spin animation
const style = document.createElement('style');
style.innerHTML = `@keyframes spin { 100% { transform: rotate(360deg); } }`;
document.head.appendChild(style);
