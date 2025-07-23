import React, { useEffect, useState } from 'react';
import { Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField, Checkbox, FormControlLabel, CircularProgress } from '@mui/material';
import Autocomplete from '@mui/material/Autocomplete';
import { createPipeline } from '../api/pipelines';
import type { CreatePipelineInput } from '../api/pipelines';
import { fetchDatasets } from '../api/datasets';
import type { Dataset } from '../api/datasets';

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
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(false); // for form submission
  const [datasetsLoading, setDatasetsLoading] = useState(false); // for datasets fetch

  useEffect(() => {
    if (!open) return;
    import('../api/assetTypes').then(({ fetchAssetTypes, fetchDatasetTypes }) => {
      fetchAssetTypes().then(setAssetTypes);
      fetchDatasetTypes().then(setDatasetTypes);
    });
    setDatasetsLoading(true);
    fetchDatasets()
      .then(setDatasets)
      .catch(() => setDatasets([]))
      .finally(() => setDatasetsLoading(false));
  }, [open]);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setForm((f: CreatePipelineInput) => ({
      ...f,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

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

  // Require all fields to be non-empty (except recurring, which is boolean)
  const isFormValid = () =>
    !!form.pipeline_name &&
    !!form.dataset_rid &&
    !!form.source_directory &&
    !!form.asset_type &&
    !!form.dataset_type;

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
        <FormControlLabel
          control={<Checkbox checked={form.recurring} onChange={handleInputChange} name="recurring" />}
          label="Recurring"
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
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>Cancel</Button>
        <Button onClick={handleSubmit} disabled={loading || !isFormValid()} variant="contained">Create</Button>
      </DialogActions>
    </Dialog>
  );
};

export default CreatePipelineDialog;
