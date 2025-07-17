import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';
import AutorenewIcon from '@mui/icons-material/Autorenew';
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import ArchiveIcon from '@mui/icons-material/Archive';
import RadioButtonUncheckedIcon from '@mui/icons-material/RadioButtonUnchecked';

export const statusIcon = (status: string) => {
  switch (status) {
    case 'done':
      return <CheckCircleIcon color="success" titleAccess="Done" />;
    case 'error':
      return <ErrorIcon color="error" titleAccess="Error" />;
    case 'running':
      return <AutorenewIcon color="primary" titleAccess="Running" />;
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
