import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import App from './App.jsx';

describe('App', () => {
  it('renders the AI Builder Studio landing shell', () => {
    render(<App />);

    expect(
      screen.getByRole('heading', { level: 1, name: 'AI Builder Studio' }),
    ).toBeInTheDocument();
  });
});
