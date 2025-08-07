import React from 'react';
import { Box, IconButton, Menu, MenuItem, ListItemIcon, ListItemText } from '@mui/material';
import MoreVertIcon from '@mui/icons-material/MoreVert';
import ArchiveIcon from '@mui/icons-material/Archive';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';
import CheckBoxIcon from '@mui/icons-material/CheckBox';
import CheckBoxOutlineBlankIcon from '@mui/icons-material/CheckBoxOutlineBlank';
import CopyButton from './CopyButton';
import PipelineStatusButton from './PipelineStatusButton';
import type { Pipeline } from '../types';

type PipelineRowProps = {
  pipeline: Pipeline;
  anchorEl: HTMLElement | null;
  onMenuOpen: (event: React.MouseEvent<HTMLElement>, pipelineId: string) => void;
  onMenuClose: (pipelineId: string) => void;
  onArchive: (pipeline: Pipeline) => void;
  onDelete: (pipeline: Pipeline) => void;
  onModify: (pipeline: Pipeline) => void;
};

const PipelineRow: React.FC<PipelineRowProps> = ({ pipeline, anchorEl, onMenuOpen, onMenuClose, onArchive, onDelete, onModify }) => {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', borderBottom: 1, borderColor: 'divider', p: 2, transition: 'background 0.2s', '&:hover': { bgcolor: 'action.hover' }, width: '100%', minWidth: 120 * 10 + 56 }}>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <PipelineStatusButton pipeline={pipeline} />
      </Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.pipeline_name}</Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>
        <CopyButton value={pipeline.source_directory} />
      </Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{pipeline.recurring ? <CheckBoxIcon color="primary" /> : <CheckBoxOutlineBlankIcon color="disabled" />}</Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.last_ingest_time || 'N/A'}</Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.last_scan_time || 'N/A'}</Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.asset_type}</Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>
        <CopyButton value={pipeline.asset_id !== undefined && pipeline.asset_id !== null ? String(pipeline.asset_id) : ''} />
      </Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.dataset_type}</Box>
      <Box sx={{ flex: 1, minWidth: 120, textAlign: 'center' }}>{pipeline.test_type}</Box>
      {/* Menu button in its own column, not sticky, no header */}
      <Box sx={{ width: 56, flexShrink: 0, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
        <IconButton size="small" onClick={(e) => onMenuOpen(e, pipeline.pipeline_uuid)}>
          <MoreVertIcon />
        </IconButton>
        <Menu
          anchorEl={anchorEl}
          open={Boolean(anchorEl)}
          onClose={() => onMenuClose(pipeline.pipeline_uuid)}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
          transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        >
          {pipeline.archived ? (
            <MenuItem onClick={() => { onArchive({ ...pipeline, archived: false, status_type: 'ready' }); onMenuClose(pipeline.pipeline_uuid); }}>
              <ListItemIcon><ArchiveIcon fontSize="small" /></ListItemIcon>
              <ListItemText>Unarchive</ListItemText>
            </MenuItem>
          ) : (
            <MenuItem onClick={() => { onArchive({ ...pipeline, archived: true, status_type: 'archived' }); onMenuClose(pipeline.pipeline_uuid); }}>
              <ListItemIcon><ArchiveIcon fontSize="small" /></ListItemIcon>
              <ListItemText>Archive</ListItemText>
            </MenuItem>
          )}
          <MenuItem onClick={() => { onModify(pipeline); onMenuClose(pipeline.pipeline_uuid); }}>
            <ListItemIcon><EditIcon fontSize="small" /></ListItemIcon>
            <ListItemText>Modify</ListItemText>
          </MenuItem>
          <MenuItem onClick={() => { onDelete(pipeline); onMenuClose(pipeline.pipeline_uuid); }}>
            <ListItemIcon><DeleteIcon fontSize="small" /></ListItemIcon>
            <ListItemText>Delete</ListItemText>
          </MenuItem>
        </Menu>
      </Box>
    </Box>
  );
};

export default PipelineRow;
