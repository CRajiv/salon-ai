
import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';
import { BookingProposal } from '../../services/chat.service';
import { ChatService } from '../../services/chat.service';

interface ChatMessage {
  role: 'assistant' | 'user';
  text: string;
}

@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.scss'
})
export class ChatComponent {
  message = '';
  isLoading = false;
  sessionId: string | null = null;
  confirmationToken: string | null = null;
  isConfirming = false;
  bookingProposal: BookingProposal | null = null;

  messages: ChatMessage[] = [
    {
      role: 'assistant',
      text: 'Welcome to SalonAI! How can I help you with your appointment today?'
    }
  ];

  constructor(private chatService: ChatService) {}

  sendMessage(): void {
    const text = this.message.trim();

    if (!text || this.isLoading) {
      return;
    }

    this.messages.push({
      role: 'user',
      text
    });

    this.message = '';
    this.isLoading = true;

    this.chatService
      .sendMessage(text, this.sessionId)
      .pipe(finalize(() => {
        this.isLoading = false;
      }))
      .subscribe({
        next: (result) => {
          this.sessionId = result.session_id;

          this.bookingProposal = result.booking_proposal;
          this.confirmationToken =
            result.booking_proposal?.token ?? null;



          this.messages.push({
            role: 'assistant',
            text: result.response
          });
        },
        error: (error) => {
          console.error('SalonAI API error:', error);

          this.messages.push({
            role: 'assistant',
            text: 'Sorry, something went wrong. Please try again.'
          });
        }
      });
  }


confirmBooking(): void {
  if (
    !this.sessionId ||
    !this.confirmationToken ||
    this.isConfirming ||
    this.isLoading
  ) {
    return;
  }

  const token = this.confirmationToken;
  const sessionId = this.sessionId;

  this.isConfirming = true;

  this.chatService
    .confirmBooking(sessionId, token)
    .pipe(finalize(() => {
      this.isConfirming = false;
    }))
    .subscribe({
      next: (result) => {
        this.bookingProposal = null;
        this.confirmationToken = null;

        if (result.status === 'confirmed') {
          this.messages.push({
            role: 'assistant',
            text: `Booking confirmed! Appointment ID: ${result.appointment_id}`
          });
        } else {
          this.messages.push({
            role: 'assistant',
            text: result.error ?? 'Booking could not be confirmed.'
          });
        }
      },
      error: (error) => {
        console.error('Booking confirmation error:', error);

        this.messages.push({
          role: 'assistant',
          text: 'Unable to confirm the booking. Please try again.'
        });
      }
    });
}

}
