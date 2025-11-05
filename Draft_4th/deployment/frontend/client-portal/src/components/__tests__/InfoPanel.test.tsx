import { render, screen } from '@testing-library/react';
import InfoPanel from '../InfoPanel';

describe('InfoPanel', () => {
  it('renders key onboarding messages', () => {
    render(<InfoPanel />);

    expect(screen.getByText(/Communi/i)).toBeInTheDocument();
    expect(screen.getByText(/Discover Your Needs/i)).toBeInTheDocument();
    expect(screen.getByText(/Smart AI Expert Matching/i)).toBeInTheDocument();
    expect(screen.getByText(/Get the Perfect Fit/i)).toBeInTheDocument();
  });
});
