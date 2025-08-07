import React, { useEffect, useState } from 'react';
import { IconButton, Popover, Typography, Box } from '@mui/material';
import HelpOutlineIcon from '@mui/icons-material/HelpOutline';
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
  // Help popover state and handlers
  const [helpAnchorEl, setHelpAnchorEl] = useState<null | HTMLElement>(null);
  const handleHelpOpen = (event: React.MouseEvent<HTMLElement>) => {
    setHelpAnchorEl(event.currentTarget);
  };
  const handleHelpClose = () => {
    setHelpAnchorEl(null);
  };
  const helpOpen = Boolean(helpAnchorEl);

  const [form, setForm] = useState<CreatePipelineInput>({
    pipeline_name: '',
    dataset_rid: '',
    source_directory: '',
    recurring: false,
    asset_type: '',
    dataset_type: '',
    asset_id: '',
    test_type: '',
  });
  const [assetTypes, setAssetTypes] = useState<string[]>([]);
  const [datasetTypes, setDatasetTypes] = useState<string[]>([]);
  const [testTypes, setTestTypes] = useState<string[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(false); // for form submission
  const [datasetsLoading, setDatasetsLoading] = useState(false); // for datasets fetch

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
    setForm((f: CreatePipelineInput) => ({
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
        asset_id: '',
        test_type: '',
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
    !!form.dataset_type &&
    typeof form.asset_id === 'number' && Number.isInteger(form.asset_id) && form.asset_id > 0;

  return (
    <Dialog open={open} onClose={onClose}>
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        Create Pipeline
        <IconButton size="small" onClick={handleHelpOpen} aria-label="Help" sx={{ ml: 'auto' }}>
          <HelpOutlineIcon fontSize="small" />
        </IconButton>
        <Popover
          open={helpOpen}
          anchorEl={helpAnchorEl}
          onClose={handleHelpClose}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
          transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        >
          <Box sx={{ p: 2, maxWidth: 350 }}>
            <Typography variant="subtitle1" gutterBottom>Field Explanations</Typography>
            <Typography variant="body2"><b>Pipeline Name</b>: A unique name for this pipeline.</Typography>
            <Typography variant="body2"><b>Dataset</b>: The dataset this pipeline will ingest into.</Typography>
            <Typography variant="body2"><b>Source Directory</b>: The directory to scan for new data (if recurring) or ingest.</Typography>
            <Typography variant="body2"><b>Recurring</b>: If checked, the pipeline will run on a schedule.</Typography>
            <Typography variant="body2"><b>Asset Type</b>: The vehicle/asset type.</Typography>
            <Typography variant="body2"><b>Asset ID</b>: The positive integer ID for the asset (e.g. for TA2 data, mark asset_type as talon and asset_id as 2).</Typography>
            <Typography variant="body2"><b>Dataset Type</b>: The type of data to ingest.</Typography>
            <Typography variant="body2"><b>Test Type</b>: The test or mission type for this pipeline (e.g. vehicle, flight, etc.).</Typography>
            <Typography variant="body2"><b>Recurring</b>: If checked, the pipeline will run on a schedule.</Typography>
          </Box>
        </Popover>
      </DialogTitle>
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
        <FormControlLabel
          control={<Checkbox checked={form.recurring} onChange={handleInputChange} name="recurring" />}
          label="Recurring"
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
