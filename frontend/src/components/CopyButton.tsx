import React, { useState } from 'react';
import { Box, Tooltip } from '@mui/material';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';

interface CopyButtonProps {
  value: string;
  display?: string;
  maxDisplayLength?: number;
}

const CopyButton: React.FC<CopyButtonProps> = ({ value, display, maxDisplayLength = 8 }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(value);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const shown = display || (value.length > maxDisplayLength ? value.slice(0, maxDisplayLength - 2) + '...' : value);

  return (
    <Tooltip title={copied ? 'Copied!' : value} placement="top">
      <Box
        component="button"
        onClick={handleCopy}
        sx={{
          display: 'inline-flex',
          alignItems: 'center',
          border: '1px solid',
          borderColor: copied ? 'primary.main' : 'divider',
          borderRadius: 1,
          px: 1.5,
          py: 0.5,
          backgroundColor: (theme) => theme.palette.action.selected,
          color: (theme) => theme.palette.text.primary,
          cursor: 'pointer',
          minWidth: 0,
          minHeight: 0,
          boxShadow: 'none',
          fontSize: '0.95em',
          transition: 'border-color 0.4s, background 0.4s, transform 0.2s',
          outline: 'none',
          maxWidth: 120,
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap',
          '&:hover': {
            backgroundColor: (theme) => theme.palette.action.hover,
          },
          '&:focus': {
            outline: 'none',
            boxShadow: 'none',
          },
          '&:active': {
            backgroundColor: (theme) => theme.palette.primary.light,
            transform: 'scale(0.96)',
            borderColor: 'primary.main',
            outline: 'none',
            boxShadow: 'none',
          },
        }}
      >
        <span style={{ maxWidth: 60, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', display: 'inline-block', verticalAlign: 'middle' }}>
          {shown}
        </span>
        <ContentCopyIcon fontSize="small" sx={{ ml: 0.5 }} />
      </Box>
    </Tooltip>
  );
};

export default CopyButton;
