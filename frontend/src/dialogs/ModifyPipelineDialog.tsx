import React, { useEffect, useState } from 'react';
import type { SelectChangeEvent } from '@mui/material/Select';
import { Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField, Checkbox, FormControlLabel, MenuItem, Select, InputLabel, FormControl } from '@mui/material';
import type { CreatePipelineInput } from '../api/createPipeline';

interface Props {
  open: boolean;
  onClose: () => void;
  pipeline: CreatePipelineInput; // The pipeline to modify
  onModified: (updated: CreatePipelineInput) => void;
}

const ModifyPipelineDialog: React.FC<Props> = ({ open, onClose, pipeline, onModified }) => {
  const [form, setForm] = useState<CreatePipelineInput>(pipeline);
  const [assetTypes, setAssetTypes] = useState<string[]>([]);
  const [datasetTypes, setDatasetTypes] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setForm(pipeline);
  }, [pipeline]);

  useEffect(() => {
    import('../api/assetTypes').then(({ fetchAssetTypes, fetchDatasetTypes }) => {
      fetchAssetTypes().then(setAssetTypes);
      fetchDatasetTypes().then(setDatasetTypes);
    });
  }, []);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setForm(f => ({
      ...f,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

  const handleSelectChange = (e: SelectChangeEvent<string>) => {
    const { name, value } = e.target;
    setForm(f => ({
      ...f,
      [name!]: value,
    }));
  };

  const handleSubmit = async () => {
    setLoading(true);
    try {
      onModified(form);
      onClose();
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onClose={onClose}>
      <DialogTitle>Modify Pipeline</DialogTitle>
      <DialogContent>
        <TextField
          margin="dense"
          label="Pipeline Name"
          name="pipeline_name"
          value={form.pipeline_name}
          onChange={handleInputChange}
          fullWidth
        />
        <TextField
          margin="dense"
          label="Dataset RID"
          name="dataset_rid"
          value={form.dataset_rid}
          onChange={handleInputChange}
          fullWidth
        />
        <TextField
          margin="dense"
          label="Source Directory"
          name="source_directory"
          value={form.source_directory}
          onChange={handleInputChange}
          fullWidth
        />
        <FormControlLabel
          control={<Checkbox checked={form.recurring} onChange={handleInputChange} name="recurring" />}
          label="Recurring"
        />
        <FormControl fullWidth margin="dense">
          <InputLabel>Asset Type</InputLabel>
          <Select
            name="asset_type"
            value={form.asset_type}
            onChange={handleSelectChange}
            label="Asset Type"
          >
            {assetTypes.map(type => (
              <MenuItem key={type} value={type}>{type}</MenuItem>
            ))}
          </Select>
        </FormControl>
        <FormControl fullWidth margin="dense">
          <InputLabel>Dataset Type</InputLabel>
          <Select
            name="dataset_type"
            value={form.dataset_type}
            onChange={handleSelectChange}
            label="Dataset Type"
          >
            {datasetTypes.map(type => (
              <MenuItem key={type} value={type}>{type}</MenuItem>
            ))}
          </Select>
        </FormControl>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>Cancel</Button>
        <Button onClick={handleSubmit} disabled={loading} variant="contained">Save</Button>
      </DialogActions>
    </Dialog>
  );
};

export default ModifyPipelineDialog;
