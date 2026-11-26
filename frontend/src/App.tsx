import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { Landing } from './pages/Landing';
import { ProjectDetail } from './pages/ProjectDetail';
import { NotFound } from './pages/NotFound';
import { routes } from './routes';

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 60_000 } } });

export function App(): React.JSX.Element {
  return <QueryClientProvider client={queryClient}><BrowserRouter><Routes><Route path="/" element={<Landing />} /><Route path="/projects/:slug" element={<ProjectDetail />} />{routes}<Route path="*" element={<NotFound />} /></Routes></BrowserRouter></QueryClientProvider>;
}
