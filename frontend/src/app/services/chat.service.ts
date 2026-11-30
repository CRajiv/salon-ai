
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface ChatResponse {
  session_id: string;
  response: string;
  booking_proposal: BookingProposal | null;
}


export interface BookingConfirmationResponse {
  status: string;
  appointment_id: number | null;
  message: string | null;
  error: string | null;
}

export interface BookingProposal {
  token: string;
  stylist_id: number;
  stylist_name: string;
  service_id: number;
  service_name: string;
  start_local: string;
}

@Injectable({
  providedIn: 'root'
})
export class ChatService {
  private readonly apiUrl = 'http://localhost:8000';

  constructor(private http: HttpClient) {}

  sendMessage(
    message: string,
    sessionId: string | null
  ): Observable<ChatResponse> {
    return this.http.post<ChatResponse>(
      `${this.apiUrl}/chat`,
      {
        message,
        session_id: sessionId
      }
    );
  }


confirmBooking(
  sessionId: string,
  token: string
): Observable<BookingConfirmationResponse> {
  return this.http.post<BookingConfirmationResponse>(
    `${this.apiUrl}/bookings/confirm`,
    {
      session_id: sessionId,
      token
    }
  );
}

}
