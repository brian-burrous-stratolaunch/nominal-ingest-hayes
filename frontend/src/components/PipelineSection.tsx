import React, { useState } from 'react';
import { Typography, Paper, IconButton, Menu, MenuItem, ListItemIcon, ListItemText, Box, Tooltip } from '@mui/material';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import MoreVertIcon from '@mui/icons-material/MoreVert';
import ArchiveIcon from '@mui/icons-material/Archive';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';
import CheckBoxIcon from '@mui/icons-material/CheckBox';
import CheckBoxOutlineBlankIcon from '@mui/icons-material/CheckBoxOutlineBlank';
import type { Pipeline } from '../types';
import { pipelineFields } from '../types';
import { statusIcon } from './PipelineIcons';

type PipelineSectionProps = {
  title: string;
  pipelines: Pipeline[];
  onArchive: (pipeline: Pipeline) => void;
  onDelete: (pipeline: Pipeline) => void;
  onModify: (pipeline: Pipeline) => void;
};

const PipelineSection: React.FC<PipelineSectionProps> = ({ title, pipelines, onArchive, onDelete, onModify }) => {
  const [anchorEls, setAnchorEls] = useState<{ [key: string]: HTMLElement | null }>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const handleCopy = (id: string) => {
    navigator.clipboard.writeText(id);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };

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
        <Box sx={{ display: 'flex', fontWeight: 600, bgcolor: 'background.paper', color: 'text.primary', p: 2, borderBottom: 1, borderColor: 'divider', width: '100%' }}>
          {pipelineFields.map(field => (
            <Box key={field.key} sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{field.label}</Box>
          ))}
          {/* No header for menu column */}
          <Box sx={{ width: 56, flexShrink: 0 }} />
        </Box>
        {pipelines.map((pipeline) => (
          <Box key={pipeline.pipeline_uuid} sx={{ display: 'flex', alignItems: 'center', borderBottom: 1, borderColor: 'divider', p: 2, transition: 'background 0.2s', '&:hover': { bgcolor: 'action.hover' }, width: '100%' }}>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{statusIcon(pipeline.status_type)}</Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.pipeline_name}</Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.source_directory}</Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.recurring ? <CheckBoxIcon color="primary" /> : <CheckBoxOutlineBlankIcon color="disabled" />}</Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.last_ingest_time || 'N/A'}</Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.last_scan_time || 'N/A'}</Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.asset_type}</Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>
              <Tooltip title={copiedId === pipeline.asset_id ? 'Copied!' : pipeline.asset_id} placement="top">
                <Box
                  component="button"
                  onClick={() => handleCopy(pipeline.asset_id)}
                  sx={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    border: '1px solid',
                    borderColor: copiedId === pipeline.asset_id ? 'primary.main' : 'divider',
                    borderRadius: 1,
                    px: 1.5,
                    py: 0.5,
                    backgroundColor: copiedId === pipeline.asset_id ? 'action.selected' : 'background.paper',
                    cursor: 'pointer',
                    minWidth: 0,
                    minHeight: 0,
                    boxShadow: 'none',
                    fontSize: '0.95em',
                    transition: 'border-color 0.2s, background 0.2s',
                    outline: 'none',
                    maxWidth: 120,
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}
                >
                  <span style={{ maxWidth: 60, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', display: 'inline-block', verticalAlign: 'middle' }}>
                    {pipeline.asset_id.length > 8 ? pipeline.asset_id.slice(0, 6) + '...' : pipeline.asset_id}
                  </span>
                  <ContentCopyIcon fontSize="small" sx={{ ml: 0.5 }} />
                </Box>
              </Tooltip>
            </Box>
            <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.dataset_type}</Box>
            {/* Menu button in its own column, not sticky, no header */}
            <Box sx={{ width: 56, flexShrink: 0, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
              <IconButton size="small" onClick={(e) => handleMenuOpen(e, pipeline.pipeline_uuid)}>
                <MoreVertIcon />
              </IconButton>
              <Menu
                anchorEl={anchorEls[pipeline.pipeline_uuid]}
                open={Boolean(anchorEls[pipeline.pipeline_uuid])}
                onClose={() => handleMenuClose(pipeline.pipeline_uuid)}
                anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
                transformOrigin={{ vertical: 'top', horizontal: 'right' }}
              >
                {pipeline.archived ? (
                  <MenuItem onClick={() => { onArchive({ ...pipeline, archived: false, status_type: 'ready' }); handleMenuClose(pipeline.pipeline_uuid); }}>
                    <ListItemIcon><ArchiveIcon fontSize="small" /></ListItemIcon>
                    <ListItemText>Unarchive</ListItemText>
                  </MenuItem>
                ) : (
                  <MenuItem onClick={() => { onArchive({ ...pipeline, archived: true, status_type: 'archived' }); handleMenuClose(pipeline.pipeline_uuid); }}>
                    <ListItemIcon><ArchiveIcon fontSize="small" /></ListItemIcon>
                    <ListItemText>Archive</ListItemText>
                  </MenuItem>
                )}
                <MenuItem onClick={() => { onModify(pipeline); handleMenuClose(pipeline.pipeline_uuid); }}>
                  <ListItemIcon><EditIcon fontSize="small" /></ListItemIcon>
                  <ListItemText>Modify</ListItemText>
                </MenuItem>
                <MenuItem onClick={() => { onDelete(pipeline); handleMenuClose(pipeline.pipeline_uuid); }}>
                  <ListItemIcon><DeleteIcon fontSize="small" /></ListItemIcon>
                  <ListItemText>Delete</ListItemText>
                </MenuItem>
              </Menu>
            </Box>
          </Box>
        ))}
      </Paper>
    </Box>
  );
};

export default PipelineSection;
