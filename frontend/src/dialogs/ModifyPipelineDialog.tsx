import React, { useEffect, useState } from 'react';
import { Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField, Checkbox, FormControlLabel, CircularProgress } from '@mui/material';
import Autocomplete from '@mui/material/Autocomplete';
import type { CreatePipelineInput } from '../api/pipelines';
import { fetchDatasets } from '../api/datasets';
import type { Dataset } from '../api/datasets';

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
  const [testTypes, setTestTypes] = useState<string[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(false);
  const [datasetsLoading, setDatasetsLoading] = useState(false);

  useEffect(() => {
    setForm(pipeline);
  }, [pipeline]);

  // Require all fields to be non-empty (except recurring, which is boolean)
  const isFormValid = () =>
    !!form.pipeline_name &&
    !!form.dataset_rid &&
    !!form.source_directory &&
    !!form.asset_type &&
    !!form.dataset_type &&
    typeof form.asset_id === 'number' && Number.isInteger(form.asset_id) && form.asset_id > 0;

  useEffect(() => {
    if (!open) return;
    import('../api/assetTypes').then(({ fetchAssetTypes, fetchDatasetTypes }) => {
      fetchAssetTypes().then(setAssetTypes);
      fetchDatasetTypes().then(setDatasetTypes);
    });
    // Fetch test types
    fetch('/api/pipelines/test_types')
      .then(res => res.json())
      .then(setTestTypes)
      .catch(() => setTestTypes([]));
    setDatasetsLoading(true);
    fetchDatasets()
      .then(setDatasets)
      .catch(() => setDatasets([]))
      .finally(() => setDatasetsLoading(false));
  }, [open]);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setForm(f => ({
      ...f,
      [name]:
        type === 'checkbox'
          ? checked
          : name === 'asset_id'
          ? value === '' ? '' : Math.max(0, parseInt(value.replace(/\D/g, ''), 10) || 0)
          : value,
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
      <DialogContent sx={{ minWidth: 480 }}>
        <TextField
          margin="dense"
          label="Pipeline Name"
          name="pipeline_name"
          value={form.pipeline_name}
          onChange={handleInputChange}
          fullWidth
        />
        <Autocomplete
          options={datasets}
          getOptionLabel={option => option.name ? `${option.name} (${option.rid})` : option.rid}
          value={datasets.find(ds => ds.rid === form.dataset_rid) || null}
          onChange={(_, value) => setForm(f => ({ ...f, dataset_rid: value ? value.rid : '' }))}
          loading={datasetsLoading}
          renderInput={params => (
            <TextField
              {...params}
              label="Dataset"
              margin="dense"
              fullWidth
              InputProps={{
                ...params.InputProps,
                endAdornment: (
                  <>
                    {datasetsLoading ? <CircularProgress color="inherit" size={20} /> : null}
                    {params.InputProps.endAdornment}
                  </>
                ),
              }}
            />
          )}
        />
        <TextField
          margin="dense"
          label="Source Directory"
          name="source_directory"
          value={form.source_directory}
          onChange={handleInputChange}
          fullWidth
        />
        <Autocomplete
          freeSolo
          options={assetTypes}
          value={form.asset_type}
          onChange={(_, value) => setForm(f => ({ ...f, asset_type: value || '' }))}
          onInputChange={(_, value) => setForm(f => ({ ...f, asset_type: value }))}
          renderInput={params => (
            <TextField {...params} label="Asset Type" margin="dense" fullWidth />
          )}
        />
        {form.asset_type && (
          <TextField
            margin="dense"
            label="Asset ID"
            name="asset_id"
            type="number"
            inputProps={{ min: 1, step: 1 }}
            value={form.asset_id === undefined ? '' : form.asset_id}
            onChange={handleInputChange}
            fullWidth
            error={form.asset_id !== undefined && (isNaN(Number(form.asset_id)) || Number(form.asset_id) <= 0)}
            helperText={form.asset_id !== undefined && (isNaN(Number(form.asset_id)) || Number(form.asset_id) <= 0) ? 'Asset ID must be a positive integer' : ''}
          />
        )}
        <FormControlLabel
          control={<Checkbox checked={form.recurring} onChange={handleInputChange} name="recurring" />}
          label="Recurring"
        />
        {/* Asset Type and Asset ID handled above */}
        <Autocomplete
          freeSolo
          options={datasetTypes}
          value={form.dataset_type}
          onChange={(_, value) => setForm(f => ({ ...f, dataset_type: value || '' }))}
          onInputChange={(_, value) => setForm(f => ({ ...f, dataset_type: value }))}
          renderInput={params => (
            <TextField {...params} label="Dataset Type" margin="dense" fullWidth />
          )}
        />
        <Autocomplete
          freeSolo
          options={testTypes}
          value={form.test_type}
          onChange={(_, value) => setForm(f => ({ ...f, test_type: value || '' }))}
          onInputChange={(_, value) => setForm(f => ({ ...f, test_type: value }))}
          renderInput={params => (
            <TextField {...params} label="Test Type" margin="dense" fullWidth />
          )}
        />
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>Cancel</Button>
        <Button onClick={handleSubmit} disabled={loading || !isFormValid()} variant="contained">Save</Button>
      </DialogActions>
    </Dialog>
  );
};

export default ModifyPipelineDialog;
