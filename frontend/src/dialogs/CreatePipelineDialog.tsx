import React, { useEffect, useState } from 'react';
import type { SelectChangeEvent } from '@mui/material/Select';
import { Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField, Checkbox, FormControlLabel, MenuItem, Select, InputLabel, FormControl } from '@mui/material';
import { createPipeline } from '../api/pipelines';
import type { CreatePipelineInput } from '../api/pipelines';

interface Props {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}

const CreatePipelineDialog: React.FC<Props> = ({ open, onClose, onCreated }) => {
  const [form, setForm] = useState<CreatePipelineInput>({
    pipeline_name: '',
    dataset_rid: '',
    source_directory: '',
    recurring: false,
    asset_type: '',
    dataset_type: '',
  });
  const [assetTypes, setAssetTypes] = useState<string[]>([]);
  const [datasetTypes, setDatasetTypes] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    import('../api/assetTypes').then(({ fetchAssetTypes, fetchDatasetTypes }) => {
      fetchAssetTypes().then(setAssetTypes);
      fetchDatasetTypes().then(setDatasetTypes);
    });
  }, []);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setForm((f: CreatePipelineInput) => ({
      ...f,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

  const handleSelectChange = (e: SelectChangeEvent<string>) => {
    const { name, value } = e.target;
    setForm((f: CreatePipelineInput) => ({
      ...f,
      [name!]: value,
    }));
  };

  // Import SelectChangeEvent from MUI

  const handleSubmit = async () => {
    setLoading(true);
    try {
      await createPipeline(form);
      onCreated();
      onClose();
      setForm({
        pipeline_name: '',
        dataset_rid: '',
        source_directory: '',
        recurring: false,
        asset_type: '',
        dataset_type: '',
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onClose={onClose}>
      <DialogTitle>Create Pipeline</DialogTitle>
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
        <Button onClick={handleSubmit} disabled={loading} variant="contained">Create</Button>
      </DialogActions>
    </Dialog>
  );
};

export default CreatePipelineDialog;
