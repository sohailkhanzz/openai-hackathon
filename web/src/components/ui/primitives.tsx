import * as Dialog from '@radix-ui/react-dialog';
import * as Tooltip from '@radix-ui/react-tooltip';
import { X } from 'lucide-react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';

export function Button({ tone = 'secondary', className = '', ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { tone?: 'primary' | 'secondary' | 'ghost' | 'accept' | 'reject' | 'flag' }) {
  return <button type="button" {...props} className={`button button-${tone} ${className}`} />;
}

export function Modal({ open, change, title, children }: {
  open: boolean; change: (state: boolean) => void; title: string; children: ReactNode;
}) {
  return <Dialog.Root open={open} onOpenChange={change}>
    <Dialog.Portal>
      <Dialog.Overlay className="dialog-overlay" />
      <Dialog.Content className="dialog">
        <div className="row spread"><Dialog.Title>{title}</Dialog.Title>
          <Dialog.Close asChild><Button tone="ghost" className="icon-button" aria-label="Close dialog"><X size={16} /></Button></Dialog.Close>
        </div>
        <Dialog.Description className="sr">TrialBridge workspace dialog</Dialog.Description>
        {children}
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}

export function Hint({ text, children }: { text: string; children: ReactNode }) {
  return <Tooltip.Provider delayDuration={120}><Tooltip.Root>
    <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
    <Tooltip.Portal><Tooltip.Content className="tooltip" sideOffset={6}>{text}</Tooltip.Content></Tooltip.Portal>
  </Tooltip.Root></Tooltip.Provider>;
}
