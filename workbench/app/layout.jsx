import './style.css';

export const metadata = {
  title: 'Kinetic | Automation Workbench',
  description: 'Plan, simulate, and source robotics projects.',
};
export default function Layout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
