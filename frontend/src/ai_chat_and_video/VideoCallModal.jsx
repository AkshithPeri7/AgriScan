import React from 'react';
import VideoCall from './VideoCall';

export default function VideoCallModal({ isOpen, onClose }) {
  return <VideoCall isModal isOpen={isOpen} onClose={onClose} />;
}
