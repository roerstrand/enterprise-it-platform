import { Component } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { GlassCardDirective } from '../shared/glass-card/glass-card.directive';

@Component({
    selector: 'app-help-page',
    imports: [MatCardModule, MatIconModule, GlassCardDirective],
    templateUrl: './help-page.html',
    styleUrl: './help-page.scss',
})
export class HelpPage {
    protected readonly terms = [
        { term: 'AI', meaning: 'Artificial intelligence. It writes a short summary of an incident and suggests a severity and a status. A person decides whether to use them.' },
        { term: 'Audit log', meaning: 'A list of who changed what, and when.' },
        { term: 'Change', meaning: 'A planned piece of work on a system. It has to be approved before it is done.' },
        { term: 'CI', meaning: 'Configuration item. Something the organisation runs and keeps track of, such as a server, a database or a service.' },
        { term: 'Incident', meaning: 'Something that is broken or does not work as it should.' },
        { term: 'Risk level', meaning: 'How likely it is that a change causes a problem: low, medium or high.' },
        { term: 'Severity', meaning: 'How serious an incident is: low, medium, high or critical.' },
        { term: 'SLA', meaning: 'Service level agreement. The agreed time to answer and to solve an incident.' },
    ];

    protected readonly statuses = [
        { term: 'Open', meaning: 'Reported, and nobody has started working on it.' },
        { term: 'In progress', meaning: 'Someone is working on it.' },
        { term: 'Resolved', meaning: 'It works again.' },
        { term: 'Closed', meaning: 'Finished. It cannot be opened again.' },
        { term: 'On track', meaning: 'There is time left before the deadline.' },
        { term: 'At risk', meaning: 'The deadline is close.' },
        { term: 'Breached', meaning: 'The deadline has passed.' },
        { term: 'Met', meaning: 'Solved before the deadline.' },
    ];
}
